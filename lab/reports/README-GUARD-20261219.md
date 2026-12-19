# README guard fix 2026-12-19 (wake 20:45Z)

After 88459f22 policy notice added `(MITNC-1.0)` in visible prose; verify_repo F-0094 counted `1.0` as number claim without a command nearby (total=1, with_command=0, share 0.0 < 0.90), readme_check rc1. Reworded README line 7 ending `(MITNC-1.0 — лицензия проекта)` -> `(лицензия MITNC).` — license name without versioned number; no guard weakening, status/skeleton unchanged. readme_check now rc0 (note: no numbers with unit in prose — honest small scope), readme_readability OK rc0.

```
[note] мерка: чисел с единицей в прозе нет — измерять нечего (это не «100%»); дрейф закрывают блок чисел и правило D
[ok] витрина: скелет, числа, команды, мерка
readme_readability: OK (no unexplained jargon patterns in visible prose)
```
