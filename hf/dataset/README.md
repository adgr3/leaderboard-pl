---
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
| Wiersze / rows | 433 |
| Zmierzone / measured | 421 |
| Jawne braki z powodem / explicit nulls with a reason | 12 |
| Benchmarki / benchmarks | 46 |
| Modele, warianty i tokenizery / models, variants and tokenizers | 58 |

Najnowszy wynik / latest result: 2026-12-20.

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
- `metric`, `direction`, `score`, `score_display`, `stderr`, `n`, `max_gen_toks`, `rerun_subset`
- `status`, `null_reason`, `measured_by`, `date`
- `submitted_by`, `verification`, `relation_to_model` — only for community submissions (`unverified` or `reproduced`)
- `deviations`, `comparable`, `comparable_reason`
- `source_repo`, `source_path`, `source_commit`, `source_sha256`, `source_url`, `source_pr`, `source_pr_status`, `file`

## Sources

- `SlayerLab/Slayer1B`
- `adgr3/leaderboard-pl`
- `adgr3/tokenizatorex`
- `huggingface:LiquidAI/LFM3-1.7B`
- `local:bielik-if-pl`
- `local:redteam-wrobel`
- `slayerlabs/benchmarks-fabryka-ai`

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
