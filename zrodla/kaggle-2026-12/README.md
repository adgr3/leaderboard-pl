# Surowe wiersze sesji Kaggle 2026-12

Publiczne kopie surowych wierszy wyników sesji Kaggle (kernel `leaderboard-kaggle-braki`), do których odsyłają rekordy `wyniki/slayer1b-1.10-*`.

- 21 plików, po jednym na rekord rankingu; nazwa pliku to `<model>__<test>.json` (np. `slayer1b-1.10-k2859__T51.json`).
- Oczyszczenie: korzeń katalogu pracy → `PRACA`, korzeń katalogu wyników Kaggle → `KAGGLE`, nazwa konta Kaggle → `KONTO`. Bez kluczy i ścieżek lokalnych.
- Wartości `score` i `n` bez zmian względem surowych plików.
- `INDEKS.json` mapuje każdy plik na rekord rankingu i podaje SHA-256 wersji publicznej i pierwotnej (pierwotna to wartość, którą wcześniej niosło pole `source.sha256`).

Sprawdzenie: `python scripts/sprawdz_zrodla.py`.
