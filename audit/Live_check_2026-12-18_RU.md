# Проверка живых инструментов, 2026-12-18

Проверено по опубликованным страницам. Reflow и Via принимают параметры в URL, поэтому прогонялись разными наборами; Paste — нет, там состояние только в браузере, поэтому проверено то, что видно в отдаче страницы.

## Via & Impedance Stack-up — изменения прошли

| Пункт задания | Прогон | Результат |
|---|---|---|
| ток перехода | `current 6`, `count 1`, `drill 0,25` | `HOLD`, FAIL «Max 1.46 A per via; need at least 5 vias», консервативно 0,73 А |
| баррель без ложной ссылки | тот же | «Barrel capacity 1.46 A — approximation of chart 6-4» |
| кольцо абсолютное | `pad 0,30`, `drill 0,25` | `BLOCKED`, внешнее 10,0 мкм (номинал 50), внутреннее −15,0 мкм (номинал 25) |
| кольцо по классу | `pad 0,36`, класс 3, внутренний слой | FAIL «Class 3 annular ring below minimum: external 50 µm; internal 25 µm» |
| допуск отверстия | все прогоны | номинал и худший случай печатаются рядом, `tol_hole 0,08` |
| дифф-режим | `model=diff_pair` | `UNKNOWN`, «differential pair is not available in this tool», таблица пустая, прочерки вместо чисел |
| microvia | `viaType=microvia`, `depth 1,6` | `BLOCKED`, «not a microvia by definition», плюс FAIL по AR 6,4:1 > 1:1 |
| `count 0` | `count=0` | `UNKNOWN`, «count must be an integer ≥ 1», без подстановки |
| `Dk(f)` | `freq 2` → `freq 10` | `Dk` 4,040 → 3,920, импеданс 52,62 → 53,34 Ом (+1,37 %) |
| stripline вне окна | `W 0,35`, `H 0,2`, `T 0,035` | WARN «ESTIMATE ONLY, outside model validity, requires W/(2H − T) ≤ 0.35» |
| матрица what-if | stripline | неприменимые ячейки «—», упора в 5 Ом нет |
| antipad | `drill 0,25`, `antipad 0,75` | Z 32,77 Ом, C 0,9848 пФ; при `pad 0,30` C 0,2387 пФ |
| `Single-ended Z` | все прогоны | заполнено, `undefined` нет |

Итог: все десять пунктов задания отражены в живом инструменте.

## Solder Paste — прошла часть

Видно в отдаче страницы (значения по умолчанию 0,55 × 0,50, `T 0,10`):

- блок называется «Geometry screen / Within guidance», оговорка про «aperture geometry only» на месте;
- «Geometric thickness limit ≤ 0.198 mm» и «Geometry range: 0 < T ≤ 0.198 mm» вместо «Recommended stencil T»;
- в таблице толщин колонка `Margin` и «Borderline» при 1,10× на 0,18 мм — правило запаса работает;
- порог подписан «AR threshold 0.66 · IPC-7525/7525B»;
- доля металла считается: `m = 0,02338 · 0,5098 · 7,4 = 0,0882 мг` — при старой константе 0,5 было бы 0,0865 мг.

Не изменилось:

- подпись «After TE assumption» и «Solder metal mass» остались;
- в шапке заявлены «Core checks: Area ratio, aspect ratio, 5-ball», но в выводе ни 5-ball, ни powder ratio нет.

Не проверено (нет параметров в URL, нужен ручной ввод): `aspect = N/A` для круга и квадрата, матрица порогов 0,66/0,60/0,55/0,50, три режима TE, блокировка при reduction 100 %, режим QFN, построчная валидация CSV.

## Reflow Profile Builder — изменения не прошли

Прогон с параметрами из задания (`liquidus 217`, `peak 245`, `targetTal 60`):

| Проверка | Ожидалось | Фактически |
|---|---|---|
| статус | `AT_LIMIT` или `OUT` | «PRODUCTION WINDOW / Primary profile window is acceptable» |
| цель TAL | TAL 59,17 < 60 → не PASS | строка «Time above liquidus 59 s — PASS» |
| скрытое плато | поле `peakHold` | поля нет; на графике узел «Peak hold · 243 °C», итог 309 с сходится только при плато ≈ 26,5 с |
| ликвидус | отдельные `solidus`/`liquidus` | одно поле; при `liquidus 219` TAL остаётся **59 с**, хотя должен упасть до 56,8 с (итог при этом меняется 309 → 312 с) |
| окно пасты из TDS | поля `TAL_min`/`TAL_max` | полей нет, окно не проверяется |
| `trueTal`, `ltd`, `superheat` | выводятся рядом | отсутствуют |
| статусы | `PASS/AT_LIMIT/OUT/UNKNOWN` | `PASS`, `WARN`, `PRODUCTION WINDOW`, «BUILD WITH CONTROLS» |

Что сделано: появился статус «BUILD WITH CONTROLS» и WARN по наклону (при `liquidus 219` наклон вышел за 3 °C/с). Но словарь остался смешанным, `PRODUCTION WINDOW` не убран, TAL не пересчитывается от ликвидуса.

## Вывод

- Via — задание выполнено, ни одного расхождения с ожидаемыми числами.
- Paste — выполнена геометрическая часть; 5-ball, TE-режимы и валидация в отдаче не видны.
- Reflow — не тронут: все три обязательных пункта (плато, TAL от ликвидуса, цель TAL) на месте, `PRODUCTION WINDOW` остался.
