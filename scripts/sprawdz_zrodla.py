"""Sprawdzenie zrodel rekordow opublikowanych w tym repozytorium.

Dla kazdego rekordu z `wyniki/*.json`, ktorego `source.repo` to `adgr3/leaderboard-pl`:

- `source.path` jest wzgledna sciezka pliku (bez spacji i dwukropka),
- plik istnieje, a jego SHA-256 zgadza sie z `source.sha256`,
- `source.commit` zawiera ten plik (jesli commit jest podany),
- `score` i `n` rekordu sa rowne wartosciom z opublikowanego pliku surowego.

Do tego `zrodla/kaggle-2026-12/INDEKS.json` musi opisywac dokladnie pliki z katalogu,
zgodnie z ich SHA-256, a kazdy wpis indeksu musi miec odpowiadajacy mu rekord.

Uruchomienie: `python scripts/sprawdz_zrodla.py`
"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WYNIKI = ROOT / "wyniki"
KATALOG = ROOT / "zrodla" / "kaggle-2026-12"
INDEKS = KATALOG / "INDEKS.json"
REPO = "adgr3/leaderboard-pl"
WZORZEC = re.compile(r"^(?!/)(?!.*//)(?!\.\.?/)(?!.*/\.\.?(/|$))"
                     r"[A-Za-z0-9._-]+(?:/[A-Za-z0-9._-]+)*\.[A-Za-z0-9]{1,8}$")


def sha256(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def rekordy():
    out = {}
    for p in sorted(WYNIKI.glob("*.json")):
        out[p.name] = json.loads(p.read_text(encoding="utf-8"))
    return out


def main():
    problemy = []
    recs = rekordy()
    nasze = {n: d for n, d in recs.items()
             if (d.get("source") or {}).get("repo") == REPO}
    for nazwa, d in nasze.items():
        src = d["source"]
        sciezka = src.get("path") or ""
        gdzie = f"{nazwa}: "
        if any(ch.isspace() for ch in sciezka) or not WZORZEC.match(sciezka):
            problemy.append(gdzie + f"source.path nie jest sciezka pliku: {sciezka!r}")
            continue
        p = ROOT / sciezka
        if not p.exists():
            problemy.append(gdzie + f"brak pliku {sciezka}")
            continue
        if sha256(p) != src.get("sha256"):
            problemy.append(gdzie + f"SHA-256 {sciezka} niezgodny z source.sha256")
            continue
        commit = src.get("commit")
        if commit:
            r = subprocess.run(["git", "-C", str(ROOT), "cat-file", "-e", f"{commit}:{sciezka}"],
                               capture_output=True, text=True)
            if r.returncode != 0:
                problemy.append(gdzie + f"commit {commit} nie zawiera {sciezka}")
        surowy = json.loads(p.read_text(encoding="utf-8"))
        if surowy.get("score") != d.get("score"):
            problemy.append(gdzie + f"score {d.get('score')} != surowy {surowy.get('score')}")
        if surowy.get("n") != d.get("n"):
            problemy.append(gdzie + f"n {d.get('n')} != surowy {surowy.get('n')}")

    if INDEKS.exists():
        idx = json.loads(INDEKS.read_text(encoding="utf-8"))["pozycje"]
        opisane = {}
        for poz in idx:
            p = KATALOG / poz["surowy"]
            if not p.exists():
                problemy.append(f"INDEKS: brak pliku {poz['surowy']}")
                continue
            if sha256(p) != poz["sha256_publiczny"]:
                problemy.append(f"INDEKS: SHA publiczny {poz['surowy']} niezgodny")
            if poz["wynik"] not in recs:
                problemy.append(f"INDEKS: brak rekordu {poz['wynik']}")
            elif (recs[poz["wynik"]].get("source") or {}).get("sha256") != poz["sha256_publiczny"]:
                problemy.append(f"INDEKS: rekord {poz['wynik']} ma inny SHA niz publiczny plik")
            opisane[poz["surowy"]] = poz["wynik"]
        pliki = {p.name for p in KATALOG.glob("*.json")} - {INDEKS.name}
        for brak in sorted(pliki - set(opisane)):
            problemy.append(f"INDEKS: plik {brak} nieopisany")
        for brak in sorted(set(opisane) - pliki):
            problemy.append(f"INDEKS: opisany {brak}, a pliku nie ma")
        if len(idx) != len({poz["surowy"] for poz in idx}):
            problemy.append("INDEKS: powtorzone pozycje")
    else:
        problemy.append("brak INDEKS.json")

    print(f"Rekordy ze zrodlem {REPO}: {len(nasze)}; pliki w indeksie: "
          f"{len(json.loads(INDEKS.read_text(encoding='utf-8'))['pozycje']) if INDEKS.exists() else 0}; "
          f"problemy: {len(problemy)}")
    for p in problemy:
        print("  - " + p)
    if problemy:
        print("WYNIK: BLAD")
        return 1
    print("WYNIK: OK (SHA, sciezki, commity i wartosci score/n zgodne)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
