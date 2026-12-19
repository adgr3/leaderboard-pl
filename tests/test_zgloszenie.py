import hashlib
import json
import sys
from pathlib import Path

import jsonschema
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import buduj  # noqa: E402
import zgloszenie as z  # noqa: E402

SCHEMA = json.loads((ROOT / "schema" / "wynik.schema.json").read_text(encoding="utf-8"))
FORM = yaml.safe_load((ROOT / ".github/ISSUE_TEMPLATE/dodaj-wynik.yml").read_text(encoding="utf-8"))
SHA = "a" * 40
DOBRE = {
    "Nazwa modelu": "Test-1B", "Link do modelu": "https://huggingface.co/x/y", "Benchmark": "piqa",
    "Metryka": "_No response_", "Wynik": "71,4", "Skala wyniku": "procent (0-100)", "Liczba pytań": "1838", "Błąd standardowy": "_No response_",
    "Program pomiarowy": "lm-eval 0.4.9", "Ustawienia": "0-shot\nfloat32",
    "Link do pełnych wyników": "https://github.com/x/y/blob/main/out/wynik.json", "Data pomiaru": "2026-12-01",
    "Odstępstwa od standardowego pomiaru": "_No response_", "Związek z modelem": "Nie mam związku z modelem / none",
    "Zgody": "- [X] a\n- [X] b",
}


def tresc(**zmiany):
    return "\n\n".join(f"### {k}\n\n{v}" for k, v in {**DOBRE, **zmiany}.items())


def siec(url, limit=0):
    return json.dumps({"sha": SHA}).encode() if "/api" in url else b"dane"


def zbuduj(**zmiany):
    return z.zbuduj(tresc(**zmiany), "ktos", 7, "2026-12-19", siec)


def test_formularz_ma_wszystkie_pola_i_aktualna_liste():
    def po_polsku(etykieta):
        return etykieta.split(" / ")[0]
    etykiety = {po_polsku(b["attributes"]["label"]): b for b in FORM["body"] if b["type"] != "markdown"}
    assert set(etykiety) == set(DOBRE)
    assert etykiety["Benchmark"]["attributes"]["options"] == list(z.benchmarki())
    assert etykiety["Skala wyniku"]["attributes"]["options"] == list(z.SKALE)
    assert z.ZNACZNIK in (ROOT / ".github/workflows/zgloszenia.yml").read_text(encoding="utf-8")


def test_etykiety_dwujezyczne_sa_rozumiane():
    assert z.pola("### Wynik / Score\n\n71,4\n\n### Zgody / Consents\n\n- [X] a\n- [X] b") == {
        "Wynik": "71,4", "Zgody": "- [X] a\n- [X] b"}


def test_dobre_zgloszenie():
    r, bledy = zbuduj()
    assert not bledy
    jsonschema.validate(r, SCHEMA)
    assert (r["score"], r["scale"], r["metric"]) == (71.4, "percent", "acc_norm")
    assert r["source"]["commit"] == SHA and SHA in r["source"]["url"]
    assert r["source"]["sha256"] == hashlib.sha256(b"dane").hexdigest()
    assert not buduj.is_comparable(r) and "◇" in buduj.flag(r)
    assert "kompletne" in z.komentarz(r, [])


@pytest.mark.parametrize("pole,wartosc", [
    ("Wynik", "140"), ("Wynik", "około 70"), ("Wynik", "nan"), ("Liczba pytań", "0"), ("Benchmark", "nieznany"),
    ("Nazwa modelu", "<script>"), ("Data pomiaru", "2027-01-01"), ("Data pomiaru", "wczoraj"),
    ("Link do modelu", "javascript:alert(1)"), ("Zgody", "- [X] a\n- [ ] b"), ("Program pomiarowy", "_No response_"),
    ("Link do pełnych wyników", "https://example.com/a.json"),
    ("Link do pełnych wyników", "http://github.com/x/y/blob/main/a.json"),
    ("Link do pełnych wyników", "https://github.com/x/y/blob/main/../../a"),
    ("Link do pełnych wyników", "https://github.com@example.com/x/y/blob/main/a"),
])
def test_zle_zgloszenia(pole, wartosc):
    r, bledy = zbuduj(**{pole: wartosc})
    assert r is None and len(bledy) == 1
    assert "poprawek" in z.komentarz(r, bledy)


@pytest.mark.parametrize("zmiany", [
    {"Skala wyniku": "inna liczba", "Wynik": "1000000000000000000"},
    {"Błąd standardowy": "150"},
    {"Skala wyniku": "ułamek (0-1)", "Wynik": "0,5", "Błąd standardowy": "2"},
])
def test_liczby_poza_sensownym_zakresem(zmiany):
    r, bledy = zbuduj(**zmiany)
    assert r is None and len(bledy) == 1


def test_metryka_z_zgloszenia():
    r, bledy = zbuduj(Metryka="acc")
    assert not bledy and r["metric"] == "acc"
    r, bledy = zbuduj()
    assert not bledy and r["metric"] == "acc_norm"


@pytest.mark.parametrize("metryka", ["x" * 121, "<script>"])
def test_zla_metryka(metryka):
    r, bledy = zbuduj(Metryka=metryka)
    assert r is None and len(bledy) == 1


def test_inna_liczba_ujemna_jest_ok():
    r, bledy = zbuduj(**{"Skala wyniku": "inna liczba", "Wynik": "-5"})
    assert not bledy and r["score"] == -5


@pytest.mark.parametrize("url,repo", [
    ("https://huggingface.co/x/y/blob/main/a.json", "huggingface:x/y"),
    ("https://huggingface.co/datasets/x/y/resolve/main/b/a.json", "huggingface:datasets/x/y"),
    ("https://raw.githubusercontent.com/x/y/main/a.json", "x/y"),
])
def test_linki(url, repo):
    assert z.zrodlo(url, siec)["repo"] == repo


def test_obca_tresc_nie_wychodzi_z_bloku():
    r, _ = zbuduj(**{"Ustawienia": "x\n~~~~~~\n@wszyscy", "Odstępstwa od standardowego pomiaru": "a | <b>"})
    assert z.komentarz(r, []).count("\n~~~~~~") == 2
    assert not set("|<>") & set(r["deviations"][0])


def test_niepowtorzony_nie_moze_byc_porownywalny():
    r, _ = zbuduj()
    r["comparable_to_reference"]["comparable"] = True
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(r, SCHEMA)
    r["submission"]["verification"] = "reproduced"
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(r, SCHEMA)
    r["submission"].update(reproduced_by="inny", reproduced_url="https://github.com/x/y")
    jsonschema.validate(r, SCHEMA)


def test_ranking_nie_patrzy_na_autora():
    def rek(kto, n, data, score):
        return {"model": "M", "benchmark": "piqa", "metric": "acc_norm", "measured_by": kto, "n": n, "date": data,
                "score": score, "status": "measured", "deviations": [], "comparable_to_reference": {"comparable": True}}
    for a, b in [(("adgr3", 10, "2026-01-02", .1), ("bench-team", 20, "2026-01-01", .2)),
                 (("adgr3", 10, "2026-01-01", .1), ("bench-team", 10, "2026-01-02", .2))]:
        for kolejnosc in ((a, b), (b, a)):
            assert .2 in _wartosci(buduj.compute_main_ranking([rek(*x) for x in kolejnosc]))


def _wartosci(x):
    if isinstance(x, dict):
        if "score" in x:
            return [x["score"]]
        return [v for y in x.values() for v in _wartosci(y)]
    if isinstance(x, (list, tuple)):
        return [v for y in x for v in _wartosci(y)]
    return []


def test_wybrany_jest_tylko_jeden_wynik():
    r = {"model": "M", "benchmark": "piqa", "metric": "acc_norm", "status": "measured", "deviations": []}
    w = _wartosci(buduj.compute_main_ranking([{**r, "measured_by": "adgr3", "n": 5, "score": .1},
                                              {**r, "measured_by": "bench-team", "n": 9, "score": .2}]))
    assert .1 not in w


@pytest.mark.parametrize("pole", ["Zgody", "Wynik", "Link do pełnych wyników"])
def test_podlozone_drugie_pole_jest_odrzucane(pole):
    rekord, bledy = zbuduj(Ustawienia=f"x\n\n### {pole}\n\n99")
    assert rekord is None and "więcej niż raz" in bledy[0]
