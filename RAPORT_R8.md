# RAPORT R8

## Zakres
- Gałąź robocza: `r8-claw-hle` (bez push).
- LiveClaw pominięty (oczekuje na sędziego).

## Wykonane
- Dodano rekord `Claw-Eval General (EN)` dla `bielik-11b-v3.1` z `D:\VPSabrykaench\claw-evalesearchpi-benchmarks\claw-eval-generalesultsielik-11b-v3.1.json`: pass^3 2.4096385542168677% ± 1.6832180075559027%, n=83, mean 32.145983935742976%.
- Źródło: `slayerlabs/benchmarks-fabryka-ai` PR #373 (open), commit `da7b2851394d33cfb6b39ad0d1040719f7a5703d`, path `research/api-benchmarks/claw-eval-general/results/bielik-11b-v3.1.json`, sha256 `36ea90c84ab843d4ae5013dc6db91f7af43259ff3539030b2c679b41d9589d3d`.
- Odstępstwo jawnie zapisane: sędzia Claude Sonnet 5.5 via Anthropic Message Batches (zamiast gemini-3-flash), podzbiór 83 EN (30 mock + 53 sandbox), 60 ZH i 25 SERP pominięte; rekord oznaczony jako nieporównywalny do karty modelu.
- Dodano rekord odniesienia `LFM3-1.7B` z karty modelu: 51.40 pass^3, n=161, `measured_by=model-card`, oznaczony jako nieporównywalny.
- HLE dla Bielika (`5.4217`, PR #358) już był w `wyniki/` — bez zmian.
- Dodano opis benchmarku `Claw-Eval General (EN)` w `opisy/benchmarki.yaml`.
- Zaktualizowano `schema/wynik.schema.json`: dopuszczono `measured_by=model-card` dla rekordów `status=measured` bez stderr/ci95 (wartość referencyjna z karty).
- Przegenerowano artefakty: `python scripts/buduj.py`, `python scripts/eksport_hf.py`.

## Weryfikacja
- `python scripts/buduj.py --check` — OK
- `python scripts/eksport_hf.py --check` — OK
- `python -m pytest -q` — 11 passed, 1 skipped

STATUS=GOTOWE
