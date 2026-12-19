import argparse
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WYNIKI = ROOT / "wyniki"
OPISY = ROOT / "opisy" / "benchmarki.yaml"
OUT_DATA = ROOT / "hf" / "dataset" / "data"
SPACE = ROOT / "hf" / "space"


def load_opisy():
    import yaml  # required: a missing PyYAML must fail loudly, not drop all descriptions
    if not OPISY.exists():
        raise SystemExit(f"missing {OPISY}")
    return yaml.safe_load(OPISY.read_text(encoding="utf-8")) or {}


def load_records():
    recs = []
    for p in sorted(WYNIKI.glob("*.json"), key=lambda p: p.name):
        d = json.loads(p.read_text(encoding="utf-8"))
        d["_file"] = p.name
        recs.append(d)
    recs.sort(key=lambda r: (r.get("benchmark",""), r.get("model",""), r.get("metric",""), r.get("measured_by",""), r.get("_file","")))
    return recs


SCALE_VALUES = {"fraction", "percent", "raw"}

def is_percent(r):
    scale = r.get("scale")
    if scale in SCALE_VALUES:
        return scale in ("fraction", "percent")
    m = (r.get("metric") or "").lower()
    b = (r.get("benchmark") or "").lower()
    if "byte_perplexity" in m or "perplexity" in m or "bytes per token" in m or "fertility" in m:
        return False
    if any(x in m for x in ("acc", "pass", "accuracy")) or m in {
        "prompt_level_strict_acc","overall_acc","exact_match (flexible-extract)","ewok","omniscience_index"
    }:
        s = r.get("score")
        if s is None:
            return any(h in b for h in ("ifeval","ifbench","ruler","hle","aa-lcr","automationbench","bfcl"))
        if 0 <= s <= 1.5:
            return True
        if 0 <= s <= 100 and any(h in b for h in ("ifeval","ifbench","ifstruct","multi-if","bfcl","automationbench","aa-omniscience","aa-lcr","ruler","hle","terminal-bench","humanity")):
            return True
    return False


def score_display(r):
    s = r.get("score")
    if s is None:
        return None
    scale = r.get("scale")
    if scale == "fraction":
        return float(s) * 100
    if scale in ("percent", "raw"):
        return float(s)
    if is_percent(r) and 0 <= s <= 1.5:
        return s * 100
    return float(s)


def flatten(records, opisy):
    rows = []
    for r in records:
        b = r.get("benchmark")
        o = opisy.get(b, {})
        src = r.get("source") or {}
        comp = r.get("comparable_to_reference") or {}
        rows.append({
            "model": r.get("model"),
            "family": r.get("family"),
            "benchmark": b,
            "benchmark_display_pl": o.get("display_pl"),
            "benchmark_family": o.get("family"),
            "metric": r.get("metric"),
            "direction": o.get("direction"),
            "score": r.get("score"),
            "scale": r.get("scale"),
            "score_display": score_display(r),
            "stderr": r.get("stderr"),
            "n": r.get("n"),
            "status": r.get("status"),
            "null_reason": r.get("null_reason"),
            "measured_by": r.get("measured_by"),
            "submitted_by": (r.get("submission") or {}).get("login", ""),
            "verification": (r.get("submission") or {}).get("verification", ""),
            "date": r.get("date"),
            "deviations": "; ".join(r.get("deviations", [])) if r.get("deviations") else "",
            "comparable": bool(comp.get("comparable")) if isinstance(comp, dict) else None,
            "comparable_reason": comp.get("reason") if isinstance(comp, dict) else None,
            "source_repo": src.get("repo"),
            "source_path": src.get("path"),
            "source_commit": src.get("commit"),
            "source_sha256": src.get("sha256"),
            "source_url": src.get("url"),
            "source_pr": src.get("pr"),
            "file": r.get("_file"),
        })
    return rows


def write_jsonl(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")


def write_csv(path, rows, fieldnames):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k) for k in fieldnames})


def write_parquet(path, rows):
    try:
        import pyarrow as pa
        import pyarrow.parquet as pq
    except Exception as e:
        raise RuntimeError("pyarrow required for parquet export") from e
    path.parent.mkdir(parents=True, exist_ok=True)
    table = pa.Table.from_pylist(rows)
    pq.write_table(table, path, compression="zstd")


def build_dataset_card(opisy, rows):
    benches = sorted(opisy.values(), key=lambda x: x.get("display_pl",""))
    srcs = sorted({r.get("source_repo") for r in rows if r.get("source_repo")})
    measured = sum(r["status"] == "measured" for r in rows)
    latest = max((r["date"] for r in rows if r.get("date")), default="—")
    return f"""---
license: other
license_name: mixed
language:
  - pl
  - en
pretty_name: leaderboard-pl-results
task_categories:
  - text-generation
  - question-answering
tags:
  - leaderboard
  - benchmarks
  - polish
  - evaluation
configs:
  - config_name: default
    data_files:
      - split: train
        path: data/results.parquet
---

# leaderboard-pl-results

Wyniki testów polskich i otwartych modeli językowych w jednej tabeli. Każdy wiersz ma źródło, sumę SHA-256 i opis odstępstw od standardowego pomiaru.

**[Zobacz tabelę na stronie / browse the leaderboard](https://huggingface.co/spaces/SlayerLab/leaderboard-pl)** · [Dodaj wynik / submit a result](https://github.com/adgr3/leaderboard-pl/issues/new?template=dodaj-wynik.yml) · [Kod / code](https://github.com/adgr3/leaderboard-pl)

## W liczbach / at a glance

| | |
|---|---:|
| Wiersze / rows | {len(rows)} |
| Zmierzone / measured | {measured} |
| Jawne braki z powodem / explicit nulls with a reason | {len(rows) - measured} |
| Benchmarki / benchmarks | {len({r["benchmark"] for r in rows})} |
| Modele, warianty i tokenizery / models, variants and tokenizers | {len({r["model"] for r in rows})} |

Najnowszy wynik / latest result: {latest}.

## Jak użyć / usage

```python
from datasets import load_dataset

df = load_dataset("adegier/leaderboard-pl-results", split="train").to_pandas()
t = df[(df.benchmark == "multiblimp-pl") & (df.status == "measured")]
print(t.sort_values("score", ascending=False)[["model", "score", "n", "source_url"]])
```

Sprawdź kolumnę `direction`, zanim posortujesz: w części testów mniej znaczy lepiej.

Public dataset of benchmark result records used by `adgr3/leaderboard-pl`.

## Contents

English summary: benchmark results for Polish and open language models. Every row keeps its source link, checksum and known deviations.

- `data/results.parquet` and `data/results.jsonl` — flattened records from `wyniki/*.json`; `data/results.csv` holds the same rows as CSV
- `data/benchmarks.jsonl` — benchmark descriptions from `opisy/benchmarki.yaml`
- Each row keeps provenance: source repo/path/commit/SHA256/URL, deviations, comparability, status.

## Schema (results)

- `model`, `family`, `benchmark`, `benchmark_display_pl`, `benchmark_family`
- `metric`, `direction`, `score`, `score_display`, `stderr`, `n`
- `status`, `null_reason`, `measured_by`, `date`
- `submitted_by`, `verification` — only for community submissions (`unverified` or `reproduced`)
- `deviations`, `comparable`, `comparable_reason`
- `source_repo`, `source_path`, `source_commit`, `source_sha256`, `source_url`, `file`

## Sources

{chr(10).join(f'- `{s}`' for s in srcs)}

## Notes

- Compare only rows with the same benchmark, metric, and comparable settings.
- `null` / `not run` rows are explicit missing results, not measured scores.

## License

- Code: MIT.
- Our measurements (`measured_by=adgr3`): CC-BY-4.0.
- Bench team results (`measured_by=bench-team`): owned by their authors in `slayerlabs/benchmarks-fabryka-ai` (repo without a license file), cited with links to sources; not covered by this dataset's license.
- Community submissions (`measured_by=community`): CC-BY-4.0, credited to `submitted_by`.
- Model-card values: as stated on model cards.

Bench team results come from the open slayerlabs/benchmarks-fabryka-ai repository; please refer to the sources.

## Author

Autor projektu / project author: [adgr3](https://github.com/adgr3), Hugging Face: [adegier](https://huggingface.co/adegier).
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args()
    opisy = load_opisy()
    records = load_records()
    rows = flatten(records, opisy)
    bench_rows = []
    for k in sorted(opisy.keys()):
        v = dict(opisy[k])
        v['benchmark'] = k
        bench_rows.append(v)

    OUT_DATA.mkdir(parents=True, exist_ok=True)
    SPACE.mkdir(parents=True, exist_ok=True)

    jsonl_path = OUT_DATA / 'results.jsonl'
    parquet_path = OUT_DATA / 'results.parquet'
    csv_path = OUT_DATA / 'results.csv'
    bench_path = OUT_DATA / 'benchmarks.jsonl'
    card_path = ROOT / 'hf' / 'dataset' / 'README.md'

    fieldnames = list(rows[0].keys()) if rows else []
    # deterministic content
    jsonl_content = ''.join(json.dumps(r, ensure_ascii=False, sort_keys=True) + '\n' for r in rows)
    bench_content = ''.join(json.dumps(r, ensure_ascii=False, sort_keys=True) + '\n' for r in bench_rows)
    card_content = build_dataset_card(opisy, rows)

    # space copies
    space_results = SPACE / 'results.json'
    space_bench = SPACE / 'benchmarks.json'
    space_results_content = json.dumps(rows, ensure_ascii=False, sort_keys=True, indent=2) + '\n'
    space_bench_content = json.dumps(bench_rows, ensure_ascii=False, sort_keys=True, indent=2) + '\n'

    if args.check:
        for path, content in [(jsonl_path, jsonl_content), (bench_path, bench_content), (card_path, card_content), (space_results, space_results_content), (space_bench, space_bench_content)]:
            if not path.exists():
                print(f'{path.relative_to(ROOT)} missing'); raise SystemExit(1)
            if path.read_text(encoding='utf-8') != content:
                print(f'{path.relative_to(ROOT)} out of date'); raise SystemExit(1)
        if not parquet_path.exists():
            print('hf/dataset/data/results.parquet missing'); raise SystemExit(1)
        if not csv_path.exists():
            print('hf/dataset/data/results.csv missing'); raise SystemExit(1)
        # parquet/csv checked by regeneration to temp compare? cheap enough: regenerate and compare bytes
        import tempfile, filecmp, shutil
        with tempfile.TemporaryDirectory() as td:
            td=Path(td)
            tp=td/'r.parquet'; tc=td/'r.csv'
            write_parquet(tp, rows); write_csv(tc, rows, fieldnames)
            # Compare table contents, not bytes: parquet metadata embeds the pyarrow version.
            import pyarrow.parquet as pq
            if pq.read_table(tp).to_pylist()!=pq.read_table(parquet_path).to_pylist():
                print('hf/dataset/data/results.parquet out of date'); raise SystemExit(1)
            if tc.read_text(encoding='utf-8')!=csv_path.read_text(encoding='utf-8'):
                print('hf/dataset/data/results.csv out of date'); raise SystemExit(1)
        print('OK: hf export matches data')
        return

    jsonl_path.write_text(jsonl_content, encoding='utf-8')
    bench_path.write_text(bench_content, encoding='utf-8')
    card_path.write_text(card_content, encoding='utf-8')
    write_parquet(parquet_path, rows)
    write_csv(csv_path, rows, fieldnames)
    space_results.write_text(space_results_content, encoding='utf-8')
    space_bench.write_text(space_bench_content, encoding='utf-8')
    print('written', jsonl_path, parquet_path, csv_path, bench_path, card_path, space_results, space_bench)


if __name__ == '__main__':
    main()
