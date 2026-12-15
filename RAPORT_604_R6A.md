# RAPORT 604 / R6A — poprawki 1–6 z recenzji R6 (część A)

- Repo: `adgr3/leaderboard-pl`, gałąź `r6a-poprawki` (zmiany z lokalnej gałęzi `r6` nałożone na `main` z R7 i R8).
- Start: `727ad23` (czysty worktree od `r6`). Nowe commity: `f61d883`, `1063f27`, `6a38d93`, `6bbc8de` (+ ten raport).
- Recenzja: komentarz R6 do #604 (PR #5 w `adgr3/leaderboard-pl` nie ma komentarzy).
- Bez pushu i PR (to zadanie ich zabrania). Adresy e-mail autorów nie są nigdzie wypisywane ani dodawane.

## Tabela 1–6

| # | Poprawka | Status | Dowód |
|---|----------|--------|-------|
| 1 | Licencja danych (mixed; Bench nieobjęty) | zrobione (wcześniej) | `40bf988`; zweryfikowane: `README.md` § „Licencje danych”, `hf/dataset/README.md` frontmatter `license: other` + `license_name: mixed`, stopka `leaderboard.md`. Nigdzie nie ma zdania, że cały zbiór jest na CC-BY-4.0 — CC-BY-4.0 dotyczy tylko `measured_by=adgr3`. |
| 2 | Autorstwo od nowa, skryptem, + LogiQA 1.06, `source.pr` | zrobione (wcześniej) | `aeccb5a`, `337d211`, `727ad23`; 365 rekordów: `measured_by` = 42 × adgr3, 323 × bench-team; 0 rekordów Bench bez `source.pr`; SciCode i LCB Pro Slayer 1.09-k70000 → `measured_by=adgr3` (PR #355 / #354); LogiQA 1.06: `slayer_pelny` (0,2673; n=651) i `slayer_panel200` z odstępstwem „preliminary result”; `contributors` to loginy GitHub (bez imion/nazwisk/e-maili). |
| 3 | „±” (jedna funkcja, `scale` z danych, nie zgadywane) | **częściowo zrobione na r6 → dokończone** | Na `727ad23` 2 z 4 przypadków recenzji były nadal złe (IFStruct i LCB Pro Bielik: `± 103.0%`). `f61d883`: jawne `scale: percent` w obu rekordach (wynik i SE już w punktach procentowych); po przebudowie 4/4: HLE Bielik `5.4% ± 0.5%`, LCB Pro Bielik `1.8% ± 1.0%`, IFStruct Bielik `30.9% ± 1.0%`, IFEval LFM3 `94.6% ± 1.0%`. Dodane testy: dokładne 4 przypadki + ogólny niezmiennik „wyświetlone SE < wyświetlony wynik” dla wszystkich rekordów z SE. |
| 4 | SHA-256 źródeł z bajtów LF | zrobione + **dodany brakujący test sieciowy** | `aeccb5a`: `sha256_file(..., normalize_newlines=True)` (CRLF→LF). `6bbc8de`: `tests/test_sha_github.py` (`@pytest.mark.network`) pobiera 20 losowych źródeł (deterministycznie, seed 604) z `raw.githubusercontent.com` i porównuje SHA; `python -m pytest -q -m network` → 1 passed. Marker zarejestrowany w `pytest.ini`; domyślnie sieć jest odfiltrowana (`-m "not network"`), więc CI bez zmian zachowania. |
| 5 | Duplikat IFEval LFM3 + drobne (HLE, nawias, płodność) | zrobione | Duplikat usunięty wcześniej; `6a38d93` dodaje test braku duplikatów po `(source.path, metric, subset, model)` (bez `model` ten klucz jest wspólny dla legalnych plików wielomodelowych: HLE, płodność, bajty/token). Etykieta HLE Slayera: `display_label` = „slayer1b-1.09-k70000 (not run; PR #358)”. Uwaga o wspólnym tokenizerze Bielik-11B-v2.3 / PLLuM-8x7B jest w odstępstwach. `1063f27`: domknięte nawiasy w powodach „not run” (HLE, AA-LCR ×2, Terminal-Bench) i usunięty znak zastępczy/przedimek z początku powodu. |
| 6 | Przebudowa + walidacja (CI lokalnie) | zrobione lokalnie; push/PR pominięte | `python scripts/buduj.py`, `python scripts/eksport_hf.py`, oba `--check` zielone; walidacja schematu: 365 plików OK; patrz wyniki niżej. Push gałęzi i draft PR pominęte, bo ZADANIE_604_LB_R6A zabrania pushu/PR. |

## Testy przed/po

| Komenda | Przed (`727ad23`) | Po |
|---|---|---|
| `python scripts/buduj.py --check` | OK | OK |
| `python scripts/eksport_hf.py --check` | OK | OK |
| walidacja schematu (krok CI) | — | `validated 365 files` |
| `python -m pytest -q` | 11 passed, 1 skipped | 13 passed, 1 skipped, 1 deselected (network) |
| `python -m pytest -q -m network` | (testu nie było) | 1 passed |

`1 skipped` to `test_import_twice_identical` — wymaga lokalnych `_zrodla/` i `bielik-if-pl`, których nie ma w tym worktree.

## Uwagi / ograniczenia

- `scale` mają jawnie nadane tylko rekordy, dla których heurystyka dawała zły wynik (2 nowe + 4 wcześniejsze). Pozostałe rekordy z SE bez `scale` korzystają z heurystyki, ale ogólny test niezmiennika przechodzi. Przy ponownym imporcie `scale` trzeba by przenieść do `scripts/importuj_bench.py` — `_zrodla/` nie są dostępne w tym worktree, więc importu nie dało się tu uruchomić.
- Kontrola drugiego modelu: do wykonania przez dyrygenta.

## Po nałożeniu na `main` z R7 i R8 (15.12.2026)

- Liczby wyżej (365 rekordów, 13 testów) dotyczą gałęzi `r6` sprzed R7/R8. Na tej gałęzi jest 393 plików JSON w `wyniki/`.
- Pliki generowane (`leaderboard.md`, `docs/`, `hf/`) zbudowano od nowa skryptami, bez ręcznego łączenia.
- Test duplikatów zgłaszał rekordy Slayera 1.10 z R7, bo jeden plik panelu zawiera wiele benchmarków. To nie były duplikaty. Klucz testu to teraz `(source.path, benchmark, metric, subset, model)`.

STATUS=GOTOWE
