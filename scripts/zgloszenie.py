"""Sprawdza zgłoszenie wyniku z formularza GitHub i buduje z niego rekord JSON.

Automat (GitHub Actions) tylko sprawdza i odpowiada komentarzem, niczego nie zapisuje:
    ISSUE_BODY=... ISSUE_LOGIN=... ISSUE_NUMBER=... python scripts/zgloszenie.py --z-env --komentarz odpowiedz.md
Opiekun, po obejrzeniu zgłoszenia:
    python scripts/zgloszenie.py --issue 12 --zapisz
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = "adgr3/leaderboard-pl"
LIMIT = 50 * 1024 * 1024
SKALE = {"procent (0-100)": "percent", "ułamek (0-1)": "fraction", "inna liczba": "raw"}
LIMITY = {"percent": 100, "fraction": 1, "raw": 10**6}
ZNACZNIK = "### Link do pełnych wyników"


class Blad(Exception):
    """Błąd z komunikatem dla zgłaszającego."""


def pola(body):
    out = {}
    czesci = re.split(r"^### (.+?)[ \t]*$", (body or "").replace("\r\n", "\n"), flags=re.M)
    for nazwa, tekst in zip(czesci[1::2], czesci[2::2]):
        tekst, nazwa = tekst.strip(), nazwa.strip()
        nazwa = nazwa.split(" / ")[0]  # etykiety formularza są dwujęzyczne: "Wynik / Score"
        if nazwa in out:  # ktoś wpisał nagłówek pola w treść innego pola
            raise Blad(f"Pole „{nazwa}” występuje więcej niż raz. Usuń z odpowiedzi wiersze zaczynające się od ###.")
        out[nazwa] = "" if tekst == "_No response_" else tekst
    return out


def benchmarki():
    dane = json.loads((ROOT / "hf" / "space" / "benchmarks.json").read_text(encoding="utf-8"))
    return {b["benchmark"]: b["metric"] for b in dane}


def liczba(tekst, nazwa):
    t = tekst.replace(" ", "").replace("\u00a0", "").rstrip("%").replace(",", ".")
    if not re.fullmatch(r"-?\d+(\.\d+)?", t):
        raise Blad(f"Pole „{nazwa}” musi być jedną liczbą.")
    return float(t)


def rozbierz_link(url):
    """Zwraca (serwis, repo, wersja, ścieżka); dozwolone są tylko pliki z GitHuba i Hugging Face."""
    u = urllib.parse.urlsplit(url.strip())
    seg = [urllib.parse.unquote(s) for s in u.path.split("/") if s]
    if u.scheme == "https" and not any(s in (".", "..") or "/" in s or "\\" in s for s in seg):
        if u.netloc == "github.com" and len(seg) >= 5 and seg[2] in ("blob", "raw"):
            return "github", "/".join(seg[:2]), seg[3], "/".join(seg[4:])
        if u.netloc == "raw.githubusercontent.com" and len(seg) >= 4:
            return "github", "/".join(seg[:2]), seg[2], "/".join(seg[3:])
        if u.netloc == "huggingface.co":
            typ = seg.pop(0) if seg and seg[0] in ("datasets", "spaces") else "models"
            if len(seg) >= 5 and seg[2] in ("blob", "resolve", "raw"):
                return typ, "/".join(seg[:2]), seg[3], "/".join(seg[4:])
    raise Blad("Link do pełnych wyników musi prowadzić do konkretnego pliku na GitHubie "
               "(`github.com/…/blob/…`) albo na Hugging Face (`huggingface.co/…/blob/…`).")


def pobierz(url, limit=LIMIT):
    naglowki = {"User-Agent": "leaderboard-pl-zgloszenia"}
    token = os.environ.get("GITHUB_TOKEN")
    if token and url.startswith("https://api.github.com/"):
        naglowki["Authorization"] = f"Bearer {token}"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=naglowki), timeout=60) as r:
            dane = r.read(limit + 1)
    except (urllib.error.URLError, TimeoutError, ValueError):
        raise Blad("Nie udało się otworzyć pliku z wynikami. Sprawdź, czy link działa bez logowania.")
    if len(dane) > limit:
        raise Blad("Plik z wynikami jest większy niż 50 MB. Podaj link do mniejszego pliku z podsumowaniem.")
    if not dane:
        raise Blad("Plik z wynikami jest pusty.")
    return dane


def zrodlo(url, pobierz=pobierz):
    """Zamienia link na stałą wersję pliku i liczy jego sumę kontrolną."""
    serwis, repo, wersja, sciezka = rozbierz_link(url)
    q = lambda s: urllib.parse.quote(s, safe="/")
    api = (f"https://api.github.com/repos/{q(repo)}/commits/{urllib.parse.quote(wersja, safe='')}" if serwis == "github"
           else f"https://huggingface.co/api/{serwis}/{q(repo)}/revision/{urllib.parse.quote(wersja, safe='')}")
    try:
        sha = json.loads(pobierz(api)).get("sha") or ""
    except (ValueError, AttributeError):
        sha = ""
    if not re.fullmatch(r"[0-9a-f]{40}", sha):
        raise Blad("Nie udało się ustalić wersji pliku z wynikami.")
    if serwis == "github":
        surowy = f"https://raw.githubusercontent.com/{q(repo)}/{sha}/{q(sciezka)}"
        strona, nazwa = f"https://github.com/{q(repo)}/blob/{sha}/{q(sciezka)}", repo
    else:
        typ = "" if serwis == "models" else serwis + "/"
        surowy = f"https://huggingface.co/{typ}{q(repo)}/resolve/{sha}/{q(sciezka)}"
        strona, nazwa = f"https://huggingface.co/{typ}{q(repo)}/blob/{sha}/{q(sciezka)}", f"huggingface:{typ}{repo}"
    return {"repo": nazwa, "path": sciezka, "commit": sha,
            "sha256": hashlib.sha256(pobierz(surowy)).hexdigest(), "url": strona}


def czysty(tekst, ile=600):
    """Jedna linia bez znaków, które psują tabelę albo stronę."""
    return re.sub(r"\s+", " ", re.sub(r"[|<>`\[\]]", " ", tekst)).strip()[:ile]


def zbuduj(body, login, numer, dzis=None, pobierz=pobierz):
    """Zwraca (rekord albo None, lista błędów)."""
    try:
        p, bledy, w = pola(body), [], {}
    except Blad as e:
        return None, [str(e)]
    dzis = dzis or datetime.date.today().isoformat()

    def wez(nazwa, funkcja, wymagane=True):
        t = p.get(nazwa, "")
        if not t:
            if wymagane:
                bledy.append(f"Brakuje pola „{nazwa}”.")
            return
        try:
            w[nazwa] = funkcja(t)
        except Blad as e:
            bledy.append(str(e))

    def warunek(dobry, komunikat, wartosc):
        if not dobry:
            raise Blad(komunikat)
        return wartosc

    def data(t):
        try:
            d = datetime.date.fromisoformat(t).isoformat()
        except ValueError:
            raise Blad("Data pomiaru musi mieć postać RRRR-MM-DD, na przykład 2026-12-19.")
        return warunek(d <= dzis, "Data pomiaru jest z przyszłości.", d)

    znane = benchmarki()
    wez("Nazwa modelu", lambda t: warunek(re.fullmatch(r"[\w][\w .+()/:-]{1,79}", t),
        "Nazwa modelu może mieć od 2 do 80 znaków: litery, cyfry, spacje oraz . + - _ / : ( ).", t))
    wez("Link do modelu", lambda t: warunek(re.fullmatch(r"https://[^\s<>\"'|]{4,300}", t),
        "Link do modelu musi zaczynać się od https://.", t))
    wez("Benchmark", lambda t: warunek(t in znane, "Wybierz benchmark z listy w formularzu.", t))
    wez("Metryka", lambda t: warunek(re.fullmatch(r"[\w][\w .%()/+-]{0,119}", t),
        "Metryka może mieć do 120 znaków: litery, cyfry, spacje oraz . + - _ / ( ) %.", t), False)
    wez("Wynik", lambda t: liczba(t, "Wynik"))
    wez("Skala wyniku", lambda t: warunek(t in SKALE, "Wybierz skalę wyniku z listy.", SKALE.get(t)))
    wez("Liczba pytań", lambda t: int(warunek(re.fullmatch(r"[1-9]\d{0,9}", t.replace(" ", "")),
        "Liczba pytań musi być liczbą całkowitą większą od zera.", t.replace(" ", ""))))
    wez("Błąd standardowy", lambda t: liczba(t, "Błąd standardowy"), False)
    wez("Program pomiarowy", lambda t: czysty(t, 200))
    wez("Ustawienia", lambda t: t[:4000])
    wez("Data pomiaru", data)
    wez("Odstępstwa od standardowego pomiaru", czysty, False)
    wez("Związek z modelem", lambda t: czysty(t, 120))
    if "Wynik" in w and "Skala wyniku" in w:
        limit = LIMITY[w["Skala wyniku"]]
        if w["Skala wyniku"] == "raw" and abs(w["Wynik"]) > limit:
            bledy.append(f"Wynik spoza sensownego zakresu (od -{limit} do {limit}).")
        elif w["Skala wyniku"] != "raw" and not 0 <= w["Wynik"] <= limit:
            bledy.append(f"Wynik nie mieści się w wybranej skali (od 0 do {limit}).")
    if "Błąd standardowy" in w:
        if w["Błąd standardowy"] < 0:
            bledy.append("Błąd standardowy nie może być ujemny.")
        elif "Skala wyniku" in w and w["Błąd standardowy"] > LIMITY[w["Skala wyniku"]]:
            bledy.append("Błąd standardowy nie pasuje do wybranej skali wyniku.")
    zgody = p.get("Zgody", "")
    if len(re.findall(r"^- \[[xX]\]", zgody, flags=re.M)) < 2 or re.search(r"^- \[ \]", zgody, flags=re.M):
        bledy.append("Zaznacz obie zgody na końcu formularza.")
    wez("Link do pełnych wyników", lambda t: zrodlo(t, pobierz))
    if bledy:
        return None, bledy

    model = w["Nazwa modelu"]
    rodzina = "Inne"
    for f in sorted((ROOT / "wyniki").glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        if d["model"].lower() == model.lower():
            model, rodzina = d["model"], d["family"]
            break
    return {
        "model": model, "model_revision": None, "family": rodzina,
        "benchmark": w["Benchmark"], "benchmark_version": None, "data_revision": None, "subset": None,
        "metric": w.get("Metryka") or znane[w["Benchmark"]], "scale": w["Skala wyniku"], "score": w["Wynik"],
        "stderr": w.get("Błąd standardowy"), "ci95": None, "n": w["Liczba pytań"],
        "n_empty": None, "n_overflow": None,
        "settings": {"model_url": w["Link do modelu"], "opis": w["Ustawienia"]},
        "harness": w["Program pomiarowy"], "judge": None,
        "deviations": [w["Odstępstwa od standardowego pomiaru"]] if w.get("Odstępstwa od standardowego pomiaru") else [],
        "comparable_to_reference": {"comparable": False, "reason": "zgłoszenie społeczności, jeszcze niepowtórzone"},
        "source": w["Link do pełnych wyników"],
        "measured_by": "community", "date": w["Data pomiaru"], "status": "measured", "null_reason": None,
        "submission": {"login": login, "issue_url": f"https://github.com/{REPO}/issues/{numer}",
                       "relation_to_model": w["Związek z modelem"], "verification": "unverified"},
    }, []


def nazwa_pliku(r):
    rdzen = re.sub(r"[^\w.-]+", "_", f"{r['model']}__{r['benchmark']}__{r['metric']}")[:140]
    return f"{rdzen}__zgloszenie-{r['submission']['issue_url'].rsplit('/', 1)[1]}.json"


def tekst_json(r):
    return json.dumps(r, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def komentarz(rekord, bledy):
    if bledy:
        return ("**Zgłoszenie wymaga poprawek**\n\n" + "\n".join(f"- {b}" for b in bledy)
                + "\n\nPopraw treść zgłoszenia (menu „…” → „Edit”), a sprawdzę je jeszcze raz.\n\n"
                  "_English: please fix the items above by editing this issue; it will be checked again._\n")
    return ("**Zgłoszenie jest kompletne.** Plik z wynikami się otwiera i ma zapisaną sumę kontrolną. "
            "Teraz obejrzy je opiekun. Po przyjęciu wynik pojawi się jako „zgłoszony, niepowtórzony” "
            "i wejdzie do rankingu dopiero po powtórzeniu pomiaru przez inną osobę.\n\n"
            "_English: the submission is complete and awaits a maintainer's review._\n\n"
            "<details><summary>Przygotowany wpis</summary>\n\n~~~~~~json\n" + tekst_json(rekord) + "~~~~~~\n\n</details>\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--z-env", action="store_true")
    ap.add_argument("--komentarz")
    ap.add_argument("--issue", type=int)
    ap.add_argument("--zapisz", action="store_true")
    a = ap.parse_args()
    if a.z_env:
        body, login, numer = os.environ["ISSUE_BODY"], os.environ["ISSUE_LOGIN"], int(os.environ["ISSUE_NUMBER"])
    elif a.issue:
        d = json.loads(subprocess.run(["gh", "issue", "view", str(a.issue), "-R", REPO, "--json", "body,author"],
                                      check=True, capture_output=True, encoding="utf-8").stdout)
        body, login, numer = d["body"], d["author"]["login"], a.issue
    else:
        ap.error("podaj --issue NUMER albo --z-env")
    rekord, bledy = zbuduj(body, login, numer)
    if a.komentarz:
        Path(a.komentarz).write_text(komentarz(rekord, bledy), encoding="utf-8")
        return
    if bledy:
        raise SystemExit("\n".join(bledy))
    if not a.zapisz:
        print(tekst_json(rekord))
        return
    cel = ROOT / "wyniki" / nazwa_pliku(rekord)
    if cel.exists():
        raise SystemExit(f"{cel.name} już istnieje, nie nadpisuję")
    cel.write_text(tekst_json(rekord), encoding="utf-8", newline="\n")
    print(f"zapisano wyniki/{cel.name}")


if __name__ == "__main__":
    main()
