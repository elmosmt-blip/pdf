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

## Solder Paste — разбор по пунктам задания

Все числа совпадают с прошлой проверкой: AR 1,310, предел 0,198, объёмы 0,02750 и 0,02338, масса 0,08818, запасы 3,31 / 2,48 / 1,98 / 1,65 / 1,53 / 1,32 / 1,10. Значит, страница между двумя проверками не менялась.

| Пункт `TASK_PASTE_RU.md` | Состояние | Что видно на странице |
|---|---|---|
| 1. `aspect = N/A` для круга и квадрата | не видно | по умолчанию прямоугольник 0,55 × 0,50, `Aspect ratio 5.00 · W_min / T` |
| 2. Подбор толщины через `T_geom_max` | сделано | `Geometric thickness limit ≤ 0.198 mm`, `Geometry range: 0 < T ≤ 0.198 mm. Select a starting thickness using minimum pitch and required volume`, колонка `Margin`, «Borderline» при 1,10× |
| 3. Статус вместо `Release signal` | сделано | `Geometry screen — Within guidance` + «Aperture geometry only. Joint volume, voiding, print stability and production suitability require process validation.» |
| 4. Матрица порогов | частично | единственная подпись `AR threshold 0.66 · IPC-7525/7525B`; выбора технологии и типа пасты в выводе нет |
| 5. Режимы TE | нет | `Transferred volume 0.02338` = 0,02750 × **0,85** — зашитое допущение, подпись `After TE assumption`; режимов `measured / model / conservative` нет |
| 6. Металл вместо 0,5 | сделано | `m 0,08818 = 0,02338 · 0,5098 · 7,4`; при константе 0,5 было бы 0,0865 |
| 7. 5-ball | нет | заявлено в шапке `Core checks: Area ratio, aspect ratio, 5-ball`, в выводе ни `ball_ratio`, ни `D_min`, ни типа пасты |
| 8. Сторона апертуры | не видно | переключателя в выводе нет |
| 9. QFN | не видно | ни строки про тепловую площадку, покрытие, окна |
| 10. Валидация ввода | не видно | проверки возможны только на введённых значениях, а страница отдаёт одно состояние |
| 11. CSV | частично | список колонок прежний: `RefDes, Package, Pad_L, Pad_W, Shape, Qty, Reduction`; ни сводки, ни построчной валидации без загрузки файла не увидеть |
| 12. Тексты | нет | `After TE assumption` и `Solder metal mass` на месте |

Итого: 3 пункта сделаны, 1 частично, 3 не сделаны, 5 нельзя оценить без ручного ввода.

Проверить остальное по URL нельзя: страница игнорирует и `?shape=circle&L=0.3&W=0.3&T=0.1`, и `?shape=circle&padL=0.3&padW=0.3&stencil=0.1&te=0.92&metal=88.5&qty=1` — отдача идентична состоянию по умолчанию. Альтернативного маршрута нет: в списке `smtinsider.com/tools` калькулятор пасты ведёт только на `/solder-paste-calculator`.

## Via & Impedance — без изменений, всё проходит

Ток (`current 6` → `HOLD`, «Max 1.46 A per via; need at least 5 vias»), кольцо (`pad 0,30` → `BLOCKED`, 10,0 / −15,0 мкм), класс 3, дифф-режим (`UNKNOWN`), microvia, `count 0`, `Dk(f)` 52,62 → 53,34 Ом на 10 ГГц, stripline `ESTIMATE ONLY`, копланар `S/H < 0,25`, матрица без упора в 5 Ом, antipad.

Осталась одна правка: `model=coplanar` отвергается сообщением «Model must be microstrip, stripline or coplanar», работает `model=cpw`.
