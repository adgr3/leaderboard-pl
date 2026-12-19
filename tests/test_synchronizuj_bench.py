import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import synchronizuj_bench as sb


def wiersz(**k):
    return {"benchmark": "ifeval", "model": "bielik-x", "metric": "acc", "unit": "percent", "value": 50.0, "n": 10, **k}


def wpis(**k):
    return {"benchmark": "IFEval", "model": "bielik-x", "metric": "acc", "score": 50.0, "n": 10,
            "measured_by": "bench-team", "family": "Bielik", **k}


def por(w, r, poprz=()):
    return sb.porownaj(w, r, {"ifeval": "IFEval"}, {"IFEval"}, poprz)


def test_zgodny_wynik_bez_zmian_takze_jako_ulamek():
    assert por([wiersz()], {"a": wpis()}) == ([], [], [], [])
    assert por([wiersz()], {"a": wpis(score=0.5)}) == ([], [], [], [])


def test_nowy_i_zmieniony():
    assert len(por([wiersz()], {})[0]) == 1
    nowe, zmienione, _, _ = por([wiersz(value=51.0)], {"a": wpis()})
    assert not nowe and zmienione[0][0] == "a"


def test_cudzego_pomiaru_nie_zmienia():
    nowe, zmienione, _, _ = por([wiersz(value=51.0)], {"a": wpis(measured_by="adgr3")})
    assert len(nowe) == 1 and not zmienione


def test_do_sprawdzenia():
    assert "opisu" in por([wiersz(benchmark="nieznany")], {})[3][0]
    assert "bielik-x" in por([wiersz(model="bielik-y")], {"a": wpis()})[3][0]
    assert "kilka" in por([wiersz(value=51.0)], {"a": wpis(), "b": wpis(score=49.0)})[3][0]


def test_znikniety_jest_tylko_zglaszany():
    assert por([], {"a": wpis()}, ["ifeval|bielik-x"])[2] == ["ifeval|bielik-x"]
