# Проверка живых инструментов, 2026-12-18 (повторная)

Reflow и Via принимают параметры в URL. Paste — нет, состояние только в браузере.

## Reflow — обе ошибки исправлены

Прогон с окном AIM WS483 (Rev. 4 · 05/2015):

| Строка | Было | Стало |
|---|---|---|
| `Soak time` | `90.00 s; limit 150.00–175.00 s` — сверялось с температурным окном | `90.00 s — UNKNOWN — Soak time window or value not specified` |
| `Time above liquidus` | `AT_LIMIT — TAL target not reached` внутри окна 30–60 с | `PASS — TAL is inside the entered window. Confirm with the coldest measured channel` |
| `TAL target` | слито с окном | отдельная строка: `32.67 s — AT_LIMIT — TAL target not reached` |

Проверено ранее и держится: `solidus 217 / liquidus 219` по умолчанию, TAL 30,33 с при 219 и 32,67 с при 217, `peakHold` 30 → TAL 62,67, итог 312,50, конвейер 61,44; без плато — 282,50 и 67,96; статусы `PASS/AT_LIMIT/OUT/UNKNOWN`; `PRODUCTION WINDOW` отсутствует.

## Solder Paste — подписи исправлены, расчётная часть в отдаче не видна

Изменилось с прошлой проверки:

| Было | Стало |
|---|---|
| `Core checks: Area ratio, aspect ratio, 5-ball` | `Area ratio, aspect ratio, powder particle fit` |
| `After TE assumption` | `Assumption 85.0%` |
| `Solder metal mass` | `Metal mass under stated assumptions` + `For 1 aperture · TE 85.0% · φ 0.5098 · ρ metal 7.400 g/cm³` |
| только обязательные колонки CSV | добавлены необязательные: `Aperture_L, Aperture_W, Pitch, Package_Type, Thermal_Pad_L, Thermal_Pad_W, Coverage_pct` |

Числа не менялись: AR 1,310, предел 0,198, объёмы 0,02750 и 0,02338, масса 0,08818.

Не видно в отдаче и не проверяется без ручного ввода: значение powder-ratio, режимы TE (`measured` / `model`), селектор технологии, проверка толщины по питчу, QFN, сообщения валидации, сводка CSV. Страница параметры URL не принимает — прогон `?shape=circle&L=0.3&W=0.3&T=0.1&te=0.92&powder=T4` дал ту же отдачу.


### Панель ввода (по скриншоту)

Видно, что реализовано:

- поля металла: доля металла 88,5, плотность флюса 1,00, плотность сплава 7,40, измеренная плотность пасты — необязательное;
- блок `QFN thermal pad`: `Pad L / Pad W` 3 × 3, `Coverage (%)` 60, `Windows X × Y` 3 × 3, переключатель `Calculate window panes`;
- подсказка под блоком: «Coverage guideline: 50–80% (IPC-7525A §3.2.2.7). Typical examples: 50–70% (TI SLUA271), 50–80% (Renesas TB389)» — совпадает с заданием;
- пределы пустот: QFN 50 %, типовая 30 %, BGA 25 % / 20 % по классам, с оговоркой про приобретённую редакцию;
- поля `Measurement method` и `Via barrel exclusion rule`.

Замечания:

1. В строке пределов пустот нет диаметров: у IPC-7095C они < 50 % и < 45 % соответственно. Без них цифра 25 % читается как единственный критерий.
2. Числа в полях с десятичной запятой (88,5 / 1,00 / 7,40), а интерфейс английский. Для CSV это нормально, но при экспорте надо сохранять разделитель, выбранный пользователем, иначе часть строк отвалится.

Панель результатов в кадр не попала: значения `AR` окна, размер окна и перемычка (ожидалось 1,94 / 0,775 / 0,34) не проверены.

## Via — без изменений

`model=coplanar` по-прежнему отвергается: `UNKNOWN — Model must be microstrip, stripline or coplanar`, работает `cpw`. Остальные десять пунктов проходят.

## Итог

- Reflow — закрыто полностью.
- Paste — закрыты подписи и колонки CSV; расчётная часть требует проверки в браузере.
- Via — одна правка токена.
