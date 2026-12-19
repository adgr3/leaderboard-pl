# Reguła głównej liczby w zakładce „Modele instruct”

Strona: `hf/space` (zakładka „Modele instruct”). Kod reguły: `porownajRekordy` w `hf/space/instruct.js`.

Gdy w jednej komórce (model × test) jest kilka wyników, na wierzchu pokazujemy **jeden** wynik główny,
a resztę w rozwijanych szczegółach (`+n`) albo w „innych ustawieniach” (warianty tego samego modelu).

## Kolejność decyzji

1. **Wiersz główny z README testu** w repo zespołu Bench (`slayerlabs/benchmarks-fabryka-ai`,
   `research/api-benchmarks/<test>/README.md`). Gdy README wskazuje wiersz główny (np. dla Bielika IFEval:
   „The main row for Bielik is the API run”), to on jest główną liczbą. W praktyce: warianty serwowania
   (`-vllm`, `-vllm-no-provider`, `-vllm-t0.3`, `-modal`, `-nothink`, `-cardsampling`) to zawsze
   „inne ustawienia”, nie wiersz główny. Gdy zostały tylko warianty, główny jest ten najbliższy
   domyślnym ustawieniom (vllm → modal → nothink → cardsampling → vllm-no-provider → vllm-t0.3).
2. **Ustawienia zalecone przez autora modelu**, gdy README nie wskazuje jednej liczby: najpierw wyniki
   zmierzone z ustawieniami z karty modelu (pliki `*card_settings*`), potem spośród czystych przebiegów
   ten z największym budżetem tokenów (większy budżet = mniejsze ryzyko ucięcia odpowiedzi).
3. **Wynik zespołu Bench** ma pierwszeństwo przed innymi autorami (ale arena autora uzupełnia tylko
   puste komórki, nigdy nie przykrywa Bench).
4. **Wynik złożony** (kilka przebiegów zlepionych w jedną liczbę, np. kompozycja 32k) jest zawsze
   poniżej czystego przebiegu pełnego zbioru, nawet gdy jest wyższy albo nowszy.
5. Dalej: większe `n`, nowsza data, nazwa pliku.

Pole `max_gen_toks` i znacznik `rerun_subset` trafiają na stronę z eksportu (`scripts/eksport_hf.py`),
bo bez nich nie da się odróżnić czystego przebiegu od kompozycji.

## GPQA Diamond dla LFM3-1.7B Instruct (cztery wyniki)

README testu (`research/api-benchmarks/gpqa-diamond/README.md`): „The main row (Fabryka API, LFM3-1.7B card
settings) is NOT computed here”, a „The 32768 point is not a fresh full-198 run and has no single headline”.
Cztery zapisane wyniki to 2048 (29,29), 8192 (53,54), 16384 (58,59) i kompozycja A 32768 (64,65).

- 64,65 **odpada**: to kompozycja A (162 wyników z 16384 + 36 przeliczonych na 32768), która z definicji
  może tylko rosnąć, a README wprost nie daje jej nagłówka. Nie bierzemy najwyższej liczby.
- Ustawienia z karty autora (temperatura 0,6, top_p 0,95, rozumowanie włączone) nie mają zapisanego przebiegu.
- Wygrywa **58,59** - czysty przebieg pełnego zbioru 198 pytań z największym budżetem (16384).
  Nie jest to pomiar w ustawieniach karty; to najuczciwsza dostępna liczba, oznaczona jako odstępstwo.

## Wybór dla każdej komórki z więcej niż jednym wynikiem

| Model | Test | Wszystkie wyniki | Główna liczba | Dlaczego |
|---|---|---|---|---|
| Bielik 11B v3.1 Instruct | IFEval | 55,27 (API); 60,63 (vllm); 57,30 (vllm-no-provider); 60,26 (vllm-t0.3) | **55,27** | README: „The main row for Bielik is the API run” |
| Bielik 11B v3.1 Instruct | IFBench | 18,33 (vllm); 18,0 (vllm-t0.3) | **18,33** | tylko warianty; vllm = domyślne ustawienia szablonu, t0.3 to odstępstwo |
| Bielik 11B v3.1 Instruct | IFStruct | 30,95 (vllm); 32,1 (vllm-t0.3) | **30,95** | tylko warianty; domyślne ustawienia przed odstępstwem t0.3 |
| Bielik 11B v3.1 Instruct | Multi-IF | 48,66 (vllm); 48,58 (vllm-t0.3) | **48,66** | tylko warianty; domyślne ustawienia przed odstępstwem t0.3 |
| Bielik 11B v3.1 Instruct | GPQA Diamond | 36,36 (2048); 37,88 (8192) | **37,88** | brak wiersza głównego w README; większy budżet tokenów |
| LFM3-1.7B Instruct | GPQA Diamond | 29,29 (2048); 53,54 (8192); 58,59 (16384); 64,65 (kompozycja 32k) | **58,59** | jw. - kompozycja odpada, czysty przebieg z największym budżetem |
| LFM3-1.7B Instruct | LiveCodeBench v6 | 72,04; 73,08 (cardsampling) | **72,04** | cardsampling to wariant ustawień |
| LFM3-1.7B Instruct | SciCode | 32,64; 24,65 (nothink) | **32,64** | nothink to wariant ustawień |
| Slayer 1B 1.08 | IFEval | 18,11 (lokalnie); 16,82 (Modal A100) | **18,11** | modal to ten sam pomiar na innym GPU; lokalny to wiersz podstawowy |

W pozostałych komórkach jest po jednym wyniku (albo tylko arena autora, gdy Bench nic nie zmierzył).
