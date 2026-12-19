import json
import sys
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WYNIKI = ROOT / "wyniki"

sys.path.insert(0, str(ROOT / "scripts"))
import buduj  # noqa: E402


def test_buduj_check():
    r = subprocess.run([sys.executable, "scripts/buduj.py", "--check"], cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


def test_leaderboard_exists():
    assert (ROOT / "leaderboard.md").exists()


REVIEW_CASES = {
    "bielik-11b-v3.1__Humanity_s_Last_Exam_no_tools__accuracy__text-only.json": "5.4% ± 0.5%",
    "bielik-11b-v3.1__LiveCodeBench_Pro_25Q2_quater_2025_4_6__pass_1_accepted_all_problems_percent__default.json": "1.8% ± 1.0%",
    "bielik-11b-v3.1-vllm__IFStruct__pass_rate__default.json": "30.9% ± 1.0%",
    "lfm3-1.7b__IFEval__prompt_level_strict_acc__default.json": "94.6% ± 1.0%",
}


def load_record(name):
    return json.loads((WYNIKI / name).read_text(encoding="utf-8"))


def test_stderr_review_cases():
    for name, expected in REVIEW_CASES.items():
        assert buduj.fmt_score(load_record(name)) == expected, name


def test_zwiazek_z_modelem_w_eksporcie():
    import eksport_hf
    rec = {"model": "M", "benchmark": "piqa", "metric": "acc", "score": 1, "status": "measured",
           "submission": {"login": "ktos", "relation_to_model": "Współtworzę ten model", "verification": "unverified"}}
    assert eksport_hf.flatten([rec], {})[0]["relation_to_model"] == "Współtworzę ten model"


def test_aliasy_normalizowane_tak_samo_w_eksporcie(tmp_path, monkeypatch):
    import eksport_hf
    rec = {"model": "M", "benchmark": "ifeval", "metric": "acc", "score": 1, "status": "measured"}
    (tmp_path / "x.json").write_text(json.dumps(rec), encoding="utf-8")
    monkeypatch.setattr(eksport_hf, "WYNIKI", tmp_path)
    assert eksport_hf.load_records()[0]["benchmark"] == buduj.norm_bench("ifeval") == "IFEval"


def test_unverified_nie_jest_porownywalny():
    r = {"model": "M", "benchmark": "piqa", "metric": "acc_norm", "status": "measured", "deviations": [],
         "comparable_to_reference": {"comparable": True}, "submission": {"verification": "unverified"}}
    assert not buduj.is_comparable(r)
    r["submission"]["verification"] = "reproduced"
    assert buduj.is_comparable(r)


def test_displayed_stderr_below_score():
    for p in sorted(WYNIKI.glob("*.json")):
        r = load_record(p.name)
        r["benchmark"] = buduj.norm_bench(r.get("benchmark"))
        if r.get("stderr") in (None, 0) or r.get("score") is None or r.get("status") != "measured":
            continue
        shown = buduj.fmt_score(r)
        if "±" not in shown:
            continue
        base, se = (part.strip().rstrip("%") for part in shown.split("±"))
        assert float(se) < abs(float(base)), (p.name, shown)
