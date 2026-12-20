# Проверка живых инструментов, 2026-12-18 (повторная)

Reflow и Via принимают параметры в URL. Paste — нет, состояние только в браузере.

## Reflow — переработан, изменился с прошлой проверки

| Проверка | Прогон | Результат |
|---|---|---|
| ликвидус по умолчанию | `?preset=sac305` | `solidus 217`, `liquidus 219`, TAL **30,33 с** |
| TAL от ликвидуса | `liquidus=217` | TAL **32,67 с** — сходится с формулой |
| плато | `peakHold=30` | TAL **62,67 с**, итог **312,50 с**, конвейер **61,44 см/мин**, узел «Peak hold» на графике |
| без плато | `peakHold=0` | итог **282,50 с**, конвейер **67,96 см/мин**, скрытого времени нет |
| цель TAL | `targetTal=60`, TAL 32,67 | `AT_LIMIT` «TAL target not reached» |
| блок A | все прогоны | J-STD-020F Table 2 / Table 5 · 12/2022: пик ≤ 260, `t_p` 0/30 с, подъём 3 °C/с, спуск 6 °C/с, 25 °C → пик ≤ 480 с |
| блок B | `tds=aim_ws483` + окна | PASS / AT_LIMIT / OUT по окну AIM WS483 Rev. 4 · 05/2015, источник и редакция в каждой строке |
| статусы | — | `UNKNOWN` без TDS, `OUT` при выходе из окна: «Outside the window: Soak end temperature = 180.00 °C; limit 150.00–175.00 °C» |
| подписи | — | «J-STD-020F t_p is time within 5 °C of Tc, not an assembly TAL specification», «IPC-7530B … does not prescribe numerical TAL windows» |
| `trueTal`, LTD | — | печатаются как «not measured» |
| `PRODUCTION WINDOW` | — | отсутствует |

Остались две ошибки:

1. **Время выдержки сверяется с температурным окном.** Строка «Soak time = 90.00 s; limit 150.00–175.00 s» — 150–175 °C подставлены как пределы времени. Должно быть окно времени из TDS (для AIM в задании времени выдержки нет; для Indium 30–90 с) либо `UNKNOWN`.
2. **В строке блока B про TAL причина не та.** «Time above liquidus = 32.67 s; TAL target not reached» — 32,67 с внутри окна 30–60 с, `AT_LIMIT` вызван целью 60 с, а не окном пасты. Причину писать по окну, цель — отдельной строкой.

## Solder Paste — без изменений с прошлой проверки

Сделано: «Geometry screen», предел толщины 0,198 мм, колонка `Margin` («Borderline» 1,10×), подпись порога «IPC-7525/7525B», доля металла (0,0882 мг вместо 0,0865).

Не сделано: 5-ball заявлен в шапке, в выводе его нет; подписи «After TE assumption» и «Solder metal mass» на месте; `aspect = N/A` для круга не проверить — страница не принимает параметры (`?shape=circle&padL=0.3…` игнорируется).

## Via & Impedance — без изменений, всё проходит

Ток (`current 6` → `HOLD`, «Max 1.46 A per via; need at least 5 vias»), кольцо (`pad 0,30` → `BLOCKED`, 10,0 / −15,0 мкм), класс 3, дифф-режим (`UNKNOWN`), microvia, `count 0`, `Dk(f)` 52,62 → 53,34 Ом на 10 ГГц, stripline `ESTIMATE ONLY`, копланар `S/H < 0,25`, матрица без упора в 5 Ом, antipad.

Осталась одна правка: `model=coplanar` отвергается сообщением «Model must be microstrip, stripline or coplanar», работает `model=cpw`.
