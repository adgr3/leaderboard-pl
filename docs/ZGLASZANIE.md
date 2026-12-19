# Jak zgłosić wynik / How to submit a result

## Dla zgłaszających

1. Umieść pełne wyniki pomiaru w publicznym pliku na GitHubie albo Hugging Face.
2. Wypełnij [formularz „Dodaj wynik”](https://github.com/adgr3/leaderboard-pl/issues/new?template=dodaj-wynik.yml). Wystarczy darmowe konto na GitHubie.
3. Program sprawdzi zgłoszenie i odpowie w komentarzu. Jeśli czegoś brakuje, popraw treść zgłoszenia, a sprawdzi je ponownie.
4. Opiekun ogląda zgłoszenie i decyduje o przyjęciu.
5. Powtórzyłeś wynik z tabeli? Napisz to w polu „Ustawienia” i podaj link do swojego pliku z wynikami - opiekun dopisze powtórzenie (`reproduced_by`) do oryginalnego wpisu. Powtórzenie musi zrobić inna osoba niż zgłaszający.

Testu nie ma na liście? [Zaproponuj nowy test](https://github.com/adgr3/leaderboard-pl/issues/new?template=nowy-test.yml).

## Zasady

- **Bez publicznego pliku z wynikami nie ma wpisu.** Zapisujemy wersję pliku i jego sumę kontrolną, a potem codziennie sprawdzamy, czy się nie zmienił.
- Nowy wynik ma znak `◇`: zgłoszony, niepowtórzony. Jest widoczny w tabeli z nazwą autora, ale nie liczy się do rankingu.
- Wynik wchodzi do rankingu, gdy powtórzy go inna osoba niż zgłaszający, a jego ustawienia są porównywalne z resztą tabeli.
- Gdy ten sam test ma kilka porównywalnych wyników, liczy się ten z większą liczbą pytań, a potem nowszy. Nie ma znaczenia, kto mierzył.
- Autorzy modeli mogą zgłaszać własne wyniki. Związek z modelem zapisujemy we wpisie.
- Zgłoszone wyniki publikujemy na licencji CC-BY-4.0, z nazwą konta autora na GitHubie.

## Dla opiekuna

1. Otwórz plik z wynikami i porównaj go z formularzem: model, test, wynik, liczba pytań, ustawienia. Program sprawdza tylko, czy plik się otwiera. **Nie sprawdza, czy zawiera podaną liczbę.**
2. Na nowej gałęzi: `python scripts/zgloszenie.py --issue NUMER --zapisz`
3. `python scripts/buduj.py`, `python scripts/eksport_hf.py`, `python -m pytest -q`
4. Otwórz pull request z dopiskiem `Closes #NUMER`.

Po powtórzeniu pomiaru przez inną osobę ustaw w `submission`: `verification` na `reproduced` oraz `reproduced_by` i `reproduced_url`. Jeśli ustawienia są porównywalne, zmień też `comparable_to_reference`.

## English summary

Put your full results in a public file on GitHub or Hugging Face, then fill in the [form](https://github.com/adgr3/leaderboard-pl/issues/new?template=dodaj-wynik.yml). A script checks the submission and replies in a comment; a maintainer makes the decision. Accepted results are shown with `◇` (submitted, not reproduced) and enter the ranking only after someone else reproduces them with comparable settings. When a benchmark has several comparable results, the one with more items wins, then the newer one - who measured it does not matter. Reproduced someone's result? Say so in the form and link your results; the maintainer records it on the original entry. Submissions are published under CC-BY-4.0 with your GitHub name.
