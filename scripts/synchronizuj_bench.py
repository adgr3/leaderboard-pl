"""Przenosi wyniki z pliku zbiorczego zespołu Bench do wyniki/*.json.

Dopisuje nowe i poprawia zmienione wpisy zespołu. Niczego nie kasuje i nie rusza zgodnych wpisów:
ich źródła wskazują na stałą wersję repozytorium. Podsumowanie zapisuje do pliku --raport.
    python scripts/synchronizuj_bench.py [--raport raport.md] [--na-sucho]
"""
import argparse
import hashlib
import json
import os
import urllib.parse
import urllib.request
from pathlib import Path

from opisy import load_opisy
from common import ROOT, WYNIKI, comparable_reason, family_for_model, normalize_benchmark, sanitize

REPO = "slayerlabs/benchmarks-fabryka-ai"
PLIK = "benchmarks/results/results.jsonl"
STAN = ROOT / "schema" / "bench_stan.json"
SKALA = {"score": "fraction", "percent": "percent", "byte_ppl": "raw", "index": "raw"}


def pobierz(url):
    naglowki = {"User-Agent": "leaderboard-pl-sync"}
    token = os.environ.get("GITHUB_TOKEN")
    if token and url.startswith("https://api.github.com/"):
        naglowki["Authorization"] = f"Bearer {token}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=naglowki), timeout=60) as r:
        return r.read()


def klucz(w):
    return f"{w['benchmark']}|{w['model']}"


def ten_sam(wpis, wiersz):
    """Ta sama liczba, niezależnie od zapisu ułamkiem albo procentem."""
    s, v = wpis.get("score"), wiersz["value"]
    return s is not None and min(abs(s - v), abs(s * 100 - v) / 100, abs(s - v * 100) / 100) < 1e-6


def uwagi(wiersz):
    if wiersz.get("review_flag") in (None, "ok"):
        return []
    return wiersz.get("review_notes") or [f"review flag: {wiersz['review_flag']}"]


def czy_oczekuje_na_merge(r):
    """Wpis z otwartego PR zespołu Bench: po scaleniu zastępujemy go oficjalnym."""
    status = (r.get("source") or {}).get("pr_status") or ""
    return bool(status) and not status.startswith("merged")


def nazwa_pliku(wiersz, benchmark):
    return "__".join(sanitize(x) for x in (wiersz["model"], benchmark, wiersz["metric"], wiersz.get("variant") or "default")) + ".json"


def zaplanuj_zapis(zmienione, nowe, wpisy):
    """(pliki do usunięcia, (nazwa, wiersz, benchmark) do zapisu) - bez dubli."""
    usun, zapis = [], []
    for f, w, b in zmienione:
        if czy_oczekuje_na_merge(wpisy[f]):
            usun.append(f)
            nazwa = nazwa_pliku(w, b)
            if nazwa in wpisy and nazwa not in usun:
                continue
            zapis.append((nazwa, w, b))
        else:
            zapis.append((f, w, b))
    istniejace = set(wpisy) - set(usun)
    for w, b in nowe:
        nazwa = nazwa_pliku(w, b)
        if nazwa in istniejace:
            raise SystemExit(f"{nazwa} już istnieje, nie nadpisuję")
        istniejace.add(nazwa)
        zapis.append((nazwa, w, b))
    return usun, zapis


def wpis_z_wiersza(wiersz, benchmark, commit, pobierz):
    sciezka = urllib.parse.quote(wiersz["source"], safe="/")
    tresc = pobierz(f"https://raw.githubusercontent.com/{REPO}/{commit}/{sciezka}")
    historia = json.loads(pobierz(f"https://api.github.com/repos/{REPO}/commits?sha={commit}&path={sciezka}&per_page=1"))
    return {
        "model": wiersz["model"], "model_revision": wiersz.get("revision"), "family": family_for_model(wiersz["model"]),
        "benchmark": benchmark, "benchmark_version": wiersz.get("legacy_id"), "data_revision": wiersz.get("protocol"),
        "subset": None, "metric": wiersz["metric"], "scale": SKALA[wiersz["unit"]], "score": wiersz["value"],
        "stderr": wiersz.get("se"), "ci95": None, "n": wiersz.get("n"), "n_empty": None, "n_overflow": None,
        "settings": {k: wiersz.get(k) for k in ("variant", "protocol", "unit", "language", "category", "repo",
                                                "codesota_status", "review_flag", "review_notes")},
        "harness": {"name": wiersz.get("harness"), "commit": None}, "judge": None, "deviations": uwagi(wiersz),
        "comparable_to_reference": {"comparable": True, "reason": comparable_reason("bench-team", True)},
        "source": {"repo": REPO, "path": wiersz["source"], "commit": commit, "sha256": hashlib.sha256(tresc).hexdigest(),
                   "url": f"https://github.com/{REPO}/blob/{commit}/{sciezka}", "pr_status": "merged (main)"},
        "measured_by": "bench-team", "date": historia[0]["commit"]["committer"]["date"][:10] if historia else None,
        "status": "measured", "null_reason": None,
    }


def porownaj(wiersze, wpisy, nazwy, opisane, poprzednie=()):
    """Zwraca (nowe, zmienione, zniknęły, do sprawdzenia). wpisy: {nazwa pliku: rekord}."""
    nowe, zmienione, sprawdz, teraz = [], [], [], set()
    for w in wiersze:
        b = normalize_benchmark(nazwy.get(w["benchmark"], w["benchmark"]))
        opis = f"{b} / {w['model']}"
        teraz.add(klucz(w))
        if b not in opisane:
            sprawdz.append(f"{opis}: test nie ma u nas opisu")
            continue
        if w["unit"] not in SKALA or not isinstance(w["value"], (int, float)):
            sprawdz.append(f"{opis}: nieznana jednostka albo brak liczby")
            continue
        grupa = {f: r for f, r in wpisy.items() if r["benchmark"] == b and r["model"] == w["model"]}
        if any(ten_sam(r, w) for r in grupa.values()):
            oczekujace = [f for f, r in grupa.items() if czy_oczekuje_na_merge(r)]
            if oczekujace:
                zmienione.append((oczekujace[0], w, b))
            continue
        blizniak = [r for r in wpisy.values() if r["benchmark"] == b and r["model"] != w["model"] and ten_sam(r, w)
                    and r.get("n") == w.get("n") and r["family"] == family_for_model(w["model"])]
        zespolu = [f for f, r in grupa.items() if r["measured_by"] == "bench-team" and r["metric"] == w["metric"]]
        if blizniak:
            sprawdz.append(f"{opis}: ta sama liczba jest już pod nazwą {blizniak[0]['model']}")
        elif len(zespolu) == 1:
            zmienione.append((zespolu[0], w, b))
        elif zespolu:
            sprawdz.append(f"{opis}: kilka naszych wpisów, nie wiadomo, który zmienić")
        else:
            nowe.append((w, b))
    return nowe, zmienione, sorted(set(poprzednie) - teraz), sprawdz


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raport")
    ap.add_argument("--na-sucho", action="store_true")
    a = ap.parse_args()
    commit = json.loads(pobierz(f"https://api.github.com/repos/{REPO}/commits/main"))["sha"]
    tresc = pobierz(f"https://raw.githubusercontent.com/{REPO}/{commit}/{PLIK}").decode("utf-8")
    wiersze = [json.loads(l) for l in tresc.splitlines() if l.strip()]
    stan = json.loads(STAN.read_text(encoding="utf-8")) if STAN.exists() else {"wyniki": [], "znane_uwagi": []}
    if len(wiersze) < max(1, len(stan["wyniki"]) // 2):
        raise SystemExit(f"plik zespołu Bench ma tylko {len(wiersze)} wierszy, przerywam")
    wpisy = {p.name: json.loads(p.read_text(encoding="utf-8")) for p in sorted(WYNIKI.glob("*.json"))}
    nazwy = json.loads((ROOT / "schema" / "bench_nazwy.json").read_text(encoding="utf-8"))
    nowe, zmienione, zniknely, sprawdz = porownaj(wiersze, wpisy, nazwy, set(load_opisy()), stan["wyniki"])
    nowe_uwagi = [s for s in sprawdz if s not in stan["znane_uwagi"]]  # przyjęte wcześniej nie wracają co dzień

    linie = []
    for w, b in nowe:
        linie.append(f"- nowy: {b} / {w['model']}: {w['value']}")
    for f, w, b in zmienione:
        if czy_oczekuje_na_merge(wpisy[f]):
            linie.append(f"- zastąpiony po scaleniu PR: {b} / {w['model']}: {wpisy[f]['score']} → {w['value']}")
        else:
            linie.append(f"- zmieniony: {b} / {w['model']}: {wpisy[f]['score']} → {w['value']}")
    linie += [f"- zniknął u zespołu Bench, u nas został: {k.replace('|', ' / ')}" for k in zniknely]
    linie += [f"- do sprawdzenia: {s}" for s in nowe_uwagi]
    if not a.na_sucho:
        do_usuniecia, do_zapisu = zaplanuj_zapis(zmienione, nowe, wpisy)
        rekordy = [(f, wpis_z_wiersza(w, b, commit, pobierz)) for f, w, b in do_zapisu]  # najpierw wszystko pobierz
        for f in do_usuniecia:
            (WYNIKI / f).unlink()
        for f, r in rekordy:
            (WYNIKI / f).write_text(json.dumps(r, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
        nowy_stan = {"wyniki": sorted(klucz(w) for w in wiersze), "znane_uwagi": sorted(sprawdz)}
        if nowy_stan != stan:
            STAN.write_text(json.dumps(nowy_stan, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    tekst = "\n".join(linie)
    if a.raport:
        Path(a.raport).write_text(tekst + ("\n" if tekst else ""), encoding="utf-8")
    print(f"Bench {commit[:7]}: wierszy {len(wiersze)}, nowych {len(nowe)}, zmienionych {len(zmienione)}, "
          f"zniknęło {len(zniknely)}, do sprawdzenia {len(nowe_uwagi)}")
    print(tekst)


if __name__ == "__main__":
    main()
