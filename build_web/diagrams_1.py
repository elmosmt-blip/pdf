# -*- coding: utf-8 -*-
"""15 SVG diagrams for chapters 1..4 (DIAG_A). Original study drawings, not verbatim slide screenshots."""
from svg_lib import SVG


def build_diag_a():
    D = {}

    # ---- CH 1 ----
    s = SVG("agenda_map", 960, 430, "Дорожная карта лекции и границы русских автосубтитров")
    s.title_band("Как устроено занятие (JPG 01) и где взяты субтитры", "Учебная схема: часы из таблицы Agenda на слайде 01 и реальный интервал .srt 00:29:00–02:55:55")
    s.t(40, 106, "Строки таблицы на слайде 01 «Agenda FPGA Power Supply» (стр. 1):", size=15, bold=True)
    rows = [
        ("18:00 – 18:30", "Recap Layout", "#e0f2fe", "#0284c7"),
        ("18:30 – 19:30", "FPGA Power Supply", "#dbeafe", "#1d4ed8"),
        ("19:45 – 20:00", "Excel power Estimation", "#fef3c7", "#b45309"),
        ("20:00 – 21:30", "Lab – PI ?", "#f3e8ff", "#7c3aed"),
    ]
    for i, (tm, lbl, bg, st) in enumerate(rows):
        y = 126 + i * 52
        s.r(40, y, 175, 40, fill=bg, stroke=st, sw=1.4, rx=8)
        s.t(127, y + 26, tm, size=14, fill=st, bold=True, anchor="middle")
        s.r(230, y, 295, 40, fill="#f8fafc", stroke="#334155", sw=1.2, rx=8)
        s.t(378, y + 25, lbl, size=14, fill="#0f172a", bold=True, anchor="middle")
    s.box(575, 128, 350, 86, ["Это часы плана занятия в PDF", "18:00–21:30 по расписанию урока,", "а НЕ таймкоды видео 00:00–02:55!"], fill="#fff7ed", stroke="#ea580c", size=14, subsize=12.5)
    s.box(575, 232, 350, 98, ["Сноска и футер слайда 01", "«BD – FPGA Power Supply - 1»", "«© Copyright 2011 Xilinx»", "Окно веб-камеры: Moshe Dvilansky"], fill="#f8fafc", stroke="#64748b", size=13, subsize=12)
    # timeline bar 0..2:55:55 scaled from 00:00 to 03:00
    yb = 356
    s.r(40, yb - 14, 880, 30, fill="#f1f5f9", stroke="#475569", sw=1.4, rx=8)
    # 0..29 min hatched/no-subs (1740s out of 10755s ~ 16.2% of 880px -> 142px)
    s.r(40, yb - 14, 142, 30, fill="#fee2e2", stroke="#ef4444", sw=1.4, rx=8)
    s.r(182, yb - 14, 738, 30, fill="#dcfce7", stroke="#16a34a", sw=1.4, rx=8)
    s.t(111, yb + 5, "Нет .srt", size=11, fill="#991b1b", bold=True, anchor="middle")
    s.t(551, yb + 5, "1754 блока русских автосубтитров (ASR + машперевод), дословно в курсе", size=12, fill="#166534", bold=True, anchor="middle")
    s.t(40, yb + 38, "00:00", size=11, fill="#475569", anchor="middle")
    s.t(182, yb + 38, "00:29:00 (1740,0 с)", size=11, fill="#991b1b", bold=True, anchor="middle")
    s.t(920, yb + 38, "02:55:55 (≈10555 с)", size=11, fill="#166534", bold=True, anchor="middle")
    D[s.sid] = s.render()

    # ---- CH 1 ----
    s = SVG("deliverables_flow", 940, 410, "Что передаёт инженер на Layout (слайд 02)")
    s.title_band("Layout Deliverables — слайд 02 (стр. 4)", "Три чёрных активных пункта и один бледно-серый; справа на слайде рисунок желтого листка «To Do»")
    s.box(40, 110, 265, 92, ["Mechanical boundaries", "Механические границы", "В речи упомянут файл DXF"], fill="#e0f2fe", stroke="#0284c7", size=14, subsize=12)
    s.box(355, 110, 265, 92, ["Provide all components", "latest datasheet", "Свежие даташиты на всё"], fill="#dbeafe", stroke="#1d4ed8", size=14, subsize=12.5)
    s.box(670, 110, 240, 92, ["Layout constrains –", "deliver and review", "(так на кадре!)"], fill="#fef3c7", stroke="#b45309", size=14, subsize=12)
    s.line(305, 156, 350, 156, stroke="#0284c7")
    s.line(620, 156, 665, 156, stroke="#0284c7")
    s.r(670, 228, 240, 56, fill="#f8fafc", stroke="#cbd5e1", sw=1.2, rx=10, opacity=0.75)
    s.t(790, 253, "Layout placement Skeleton", size=12, fill="#94a3b8", bold=True, anchor="middle")
    s.t(790, 272, "(на слайде бледно-серым)", size=11, fill="#94a3b8", anchor="middle")
    s.t(40, 246, "Дословно по кадру JPG 02:", size=14, bold=True, fill="#0f172a")
    s.t(40, 272, "Баннер «Layout Deliverables», футер «BD – FPGA Power Supply - 4».", size=13)
    s.t(40, 295, "Слово «constrains» и бледный «Layout placement Skeleton» мы сохраняем без правки — это кадр!", size=12.5, fill="#475569")
    s.box(40, 318, 870, 62, ["Инженерный вывод", "Пока не переданы механика, свежие даташиты (footprint, thermal, pins) и правила разводки — тополог не должен гадать."], fill="#f0fdf4", stroke="#16a34a", size=13.5, subsize=12)
    D[s.sid] = s.render()

    # ---- CH 1 ----
    s = SVG("stackup_12l", 980, 520, "12-слойный стек JPG 03 и сравнение Ref L4 / Ref L6")
    s.title_band("Стек печатной платы на 12 медных слоёв — JPG 03 (стр. 9)", "Материал IT180A (PP 2313/2116 и CORE) · толщины по таблице стека")
    stack = [
        ("1 CS", "медь 2 mil", "#f59e0b", "#1f2937"),
        ("PP 4–5 mil", "диэлектрик IT180A", "#fef9c3", "#78350f"),
        ("2 GND", "план земли, медь 1.2 mil", "#93c5fd", "#1e3a8a"),
        ("PP / CORE", "PrePreg / CORE IT180A", "#fef9c3", "#78350f"),
        ("3 S1", "сигнал, медь 0.6 mil", "#fde68a", "#78350f"),
        ("CORE", "CORE IT180A", "#fef3c7", "#78350f"),
        ("4 PWR", "питание, медь 1.2 mil", "#fb923c", "#7c2d12"),
        ("PP / CORE", "диэлектрик", "#fef9c3", "#78350f"),
        ("5 S2", "сигнал, медь 0.6 mil", "#fde68a", "#78350f"),
        ("CORE", "диэлектрик", "#fef3c7", "#78350f"),
        ("6 GND", "план земли, медь 1.2 mil", "#93c5fd", "#1e3a8a"),
        ("PP / CORE", "диэлектрик", "#fef9c3", "#78350f"),
        ("7 PWR", "питание, медь 1.2 mil", "#fb923c", "#7c2d12"),
        ("PP / CORE", "диэлектрик", "#fef9c3", "#78350f"),
        ("8 S3", "сигнал, медь 0.6 mil", "#fde68a", "#78350f"),
        ("CORE", "диэлектрик", "#fef3c7", "#78350f"),
        ("9 GND", "план земли, медь 1.2 mil", "#93c5fd", "#1e3a8a"),
        ("PP / CORE", "диэлектрик", "#fef9c3", "#78350f"),
        ("10 S4", "сигнал, медь 0.6 mil", "#fde68a", "#78350f"),
        ("CORE", "диэлектрик", "#fef3c7", "#78350f"),
        ("11 GND", "план земли, медь 1.2 mil", "#93c5fd", "#1e3a8a"),
        ("PP", "препрег", "#fef9c3", "#78350f"),
        ("12 PS", "внешний слой, медь 2 mil", "#f59e0b", "#1f2937"),
    ]
    # Compact left-side column of all 23 rows
    y = 82
    s.t(25, 78, "Порядок слоёв сверху вниз (точные подписи кадра):", size=13, bold=True)
    for name, desc, bg, tc in stack:
        is_m = bg in ("#93c5fd", "#fb923c", "#f59e0b")
        hh = 17 if not is_m else 19
        s.r(25, y, 64, hh, fill=bg, stroke="#64748b", sw=0.6, rx=2)
        s.t(57, y + hh - 3, name if is_m else name.split()[0], size=9.5 if is_m else 8, fill=tc, bold=is_m, anchor="middle")
        if is_m:
            s.t(98, y + 13, f"{name} — {desc}", size=10.5, fill="#1e293b")
        else:
            s.t(98, y + 12, desc, size=9, fill="#64748b")
        y += hh + 1.5
    # Right comparison L4 vs L6
    s.box(450, 92, 490, 64, ["Колонки стека на слайде 03 (6 расчётных столбцов)", "«50 single», «75 ohm REF L6», «75 ohm Ref L4»,"], fill="#f8fafc", stroke="#64748b", size=12.5, subsize=12)
    s.t(455, 165, "«150 ohm diff RF Ref L6», «150 ohm diff RF Ref L4», «100 ohm diff»", size=11.5, fill="#334155")
    # Visual trace on outer layer 1 with reference L4 vs L6
    # redraw trace cleanly on right side
    s.r(430, 205, 520, 14, fill="#fcd34d", stroke="#d97706", sw=1, rx=3)
    s.t(690, 196, "Внешняя трасса (сигнальный слой)", size=11, bold=True, fill="#92400e", anchor="middle")
    s.t(690, 280, "Опорные планы на слайде 3 (GND — слои 2, 6, 9, 11):", size=12.5, bold=True)
    s.r(430, 292, 520, 18, fill="#93c5fd", stroke="#1d4ed8", sw=1, rx=3)
    s.t(690, 306, "GND 2 (слой 2 — рядом с сигналами S1 / PWR L4)", size=10, fill="#1e3a8a", bold=True, anchor="middle")
    s.r(430, 388, 520, 18, fill="#93c5fd", stroke="#1d4ed8", sw=1, rx=3)
    s.t(690, 402, "GND 6 (слой 6 — дальше от внешней трассы!)", size=10, fill="#1e3a8a", bold=True, anchor="middle")
    s.box(430, 434, 520, 66, ["Вывод по кадру и речи", "Для 75 Ω в колонках Ref L4 = 12 mil, а Ref L6 = 22 mil — дальше земля → шире трасса!"], fill="#e0f2fe", stroke="#0284c7", size=13.5, subsize=12)
    D[s.sid] = s.render()

    # Clean redraw of the small overlap artifact-free diagram width_vs_ref
    s = SVG("width_vs_ref", 900, 400, "Почему при 75 Ω ширина 12 mil на Ref L4 и 22 mil на Ref L6")
    s.title_band("Одно волновое сопротивление — разные ширины трассы", "Учебная иллюстрация по столбцам «75 ohm Ref L4» (12 mil) и «75 ohm REF L6» (22 mil) JPG 03")
    # Panel A
    s.r(30, 80, 400, 210, fill="#f8fafc", stroke="#16a34a", sw=1.8, rx=14)
    s.t(230, 108, "Опора ближе: Ref L4 → ширина 12 mil", size=14, bold=True, fill="#15803d", anchor="middle")
    s.r(70, 130, 300, 12, fill="#f59e0b", stroke="#b45309", rx=2)
    s.t(355, 140, "L1 трасса", size=11, anchor="start")
    s.r(70, 165, 300, 12, fill="#fde68a", stroke="#d97706", rx=2)
    s.t(355, 175, "H до земли", size=11)
    s.r(70, 198, 300, 16, fill="#60a5fa", stroke="#1d4ed8", rx=2)
    s.t(220, 211, "GND L4", size=10, fill="#1e3a8a", bold=True, anchor="middle")
    s.line(95, 142, 95, 196, stroke="#16a34a", arrow=True)
    s.t(105, 173, "малое H", size=11, fill="#15803d", bold=True)
    # Panel B
    s.r(470, 80, 400, 210, fill="#f8fafc", stroke="#0284c7", sw=1.8, rx=14)
    s.t(670, 108, "Опора дальше: Ref L6 → ширина 22 mil", size=14, bold=True, fill="#0369a1", anchor="middle")
    s.r(510, 130, 340, 18, fill="#f59e0b", stroke="#b45309", rx=2)
    s.t(695, 124, "трасса шире (22 mil)", size=11, fill="#92400e", bold=True, anchor="middle")
    s.r(510, 235, 340, 16, fill="#60a5fa", stroke="#1d4ed8", rx=2)
    s.t(680, 248, "GND L6", size=10, fill="#1e3a8a", bold=True, anchor="middle")
    s.line(535, 148, 535, 233, stroke="#0284c7", arrow=True)
    s.t(545, 198, "больше H", size=11, fill="#0369a1", bold=True)
    s.box(30, 310, 840, 66, ["Речь лектора (золотое правило опорного слоя)"], fill="#eef2ff", stroke="#4338ca", size=13.5)
    s.t(450, 362, "«Чем ближе сигнал к опорному слою (reference plane), то есть к земле, тем лучше»", size=13.5, fill="#3730a3", bold=True, anchor="middle")
    D[s.sid] = s.render()

    # ---- CH 2 ----
    s = SVG("fpga_buses", 960, 480, "Шины питания Spartan-6 по схеме JPG 05")
    s.title_band("General Powering Scheme — Spartan-6 FPGA (JPG 05, стр. 31)", "Оригинальная структурная перерисовка связей кадра; надписи Voltage Regulator ① / ② и VCCO взяты с кадра")
    s.box(40, 105, 200, 64, ["Voltage Regulator ①", "внешний источник 1"], fill="#e0f2fe", stroke="#0284c7", size=14)
    s.box(40, 245, 200, 74, ["Voltage Regulator ②", "на схеме шина 2,5 V"], fill="#dcfce7", stroke="#16a34a", size=14)
    s.box(345, 98, 230, 78, ["VCCINT", "«1.2V or 1V*»"], fill="#fef3c7", stroke="#d97706", size=18, subsize=14)
    s.box(345, 244, 230, 70, ["VCCAUX", "(шина 2,5 V на кадре)"], fill="#dcfce7", stroke="#16a34a", size=15)
    # Blocks VCCO
    s.r(665, 92, 260, 230, fill="#f8fafc", stroke="#475569", sw=1.5, rx=14)
    s.t(795, 118, "Блоки банков ввода-вывода", size=13, fill="#334155", bold=True, anchor="middle")
    for i in range(3):
        s.box(690, 132 + i * 56, 210, 46, "VCCO (1.2–3.3V)" if i == 0 else f"VCCO · банк {i+2}", fill="#ede9fe", stroke="#7c3aed", size=13)
    s.t(795, 315, "Буллет кадра: As few as two supplies", size=10.5, fill="#475569", anchor="middle")
    # LXT block
    s.box(345, 370, 230, 68, ["AVCC / AVTT", "LXT Only (фиолетовый)"], fill="#f3e8ff", stroke="#9333ea", size=14)
    # VREF
    s.box(665, 360, 260, 72, ["Reference Voltage VREF", "опорное напряжение"], fill="#e0f2fe", stroke="#0284c7", size=14)
    # arrows
    s.line(240, 137, 340, 137, stroke="#0284c7")
    s.line(240, 282, 340, 282, stroke="#16a34a")
    # dashed path 2.5V to VCCO
    s.path("M 240 298 L 295 298 L 295 206 L 650 206", stroke="#16a34a", sw=2, dash="7,5")
    s.line(615, 206, 660, 206, stroke="#7c3aed", sw=2)
    s.t(290, 198, "пунктирный отвод 2,5 В при VCCO = 2,5 В", size=10.5, fill="#15803d")
    s.box(30, 350, 290, 90, ["Условие сноски со звёздочкой", "*Spartan-6 FPGA LX / LXT assumes VCCO = 2.5V for min supply count"], fill="#fff7ed", stroke="#ea580c", size=12, subsize=11.5)
    D[s.sid] = s.render()

    # ---- CH 2 ----
    s = SVG("banks_vcco", 920, 390, "Зачем банкам ввода-вывода разные напряжения VCCO")
    s.title_band("Банки IO и логические уровни — речь лектора и слайд 05", "Разные банки могут питаться разными VCCO в пределах спецификации семейства")
    s.r(270, 115, 380, 170, fill="#eff6ff", stroke="#1d4ed8", sw=2, rx=18)
    s.t(460, 147, "Кристалл FPGA", size=16, bold=True, anchor="middle", fill="#1e40af")
    s.box(290, 166, 160, 92, ["Банк A", "VCCO = 3,3 В", "пример речи"], fill="#fef3c7", stroke="#d97706", size=14, subsize=12)
    s.box(470, 166, 160, 92, ["Банк B", "VCCO = 1,8 В", "пример речи"], fill="#dcfce7", stroke="#16a34a", size=14, subsize=12)
    s.box(30, 166, 205, 92, ["Память на 3,3 В", "SRT 4124.86 с", "обмен на 3,3 В"], fill="#fffbeb", stroke="#d97706", size=13)
    s.box(685, 166, 205, 92, ["Устройство Ethernet", "на 1,8 В (SRT 4130.58)", "своя группа IO 1,8 В"], fill="#f0fdf4", stroke="#16a34a", size=12.5)
    s.line(235, 212, 285, 212, stroke="#d97706")
    s.line(635, 212, 680, 212, stroke="#16a34a")
    s.box(80, 305, 760, 58, ["Слова лектора: 4080.40 — «Банки — это группы выводов ввода-вывода (IO)»", "Своя VCCO у группы даёт совместимость с разными внешними интерфейсами без внешних согласователей уровней."], fill="#eef2ff", stroke="#4338ca", size=12.5, subsize=11.5)
    D[s.sid] = s.render()

    # ---- CH 2 ----
    s = SVG("mgt_vref_chain", 940, 400, "Шины MGT и VREF: чистота напряжения")
    s.title_band("Почему MGT и опорные узлы хотят «низкое и чистое» напряжение", "Опора в речи (Virtex-6 — пять напряжений, SRT 4206.48; MGT — 1,2 В на 4215.76)")
    s.box(40, 115, 250, 90, ["Высокоскоростные MGT", "«Параллельное в последовательное»", "очень высокие частоты"], fill="#f3e8ff", stroke="#9333ea", size=13.5, subsize=12)
    s.box(345, 115, 250, 90, ["Потребность в шине питания", "«собственное чистое напряжение»", "«низкое и чистое» (4256.32)"], fill="#eef2ff", stroke="#4338ca", size=13.5, subsize=11.5)
    s.box(650, 115, 255, 90, ["Чистое напряжение трансиверов", "на JPG 05: AVCC и AVTT", "плашка «LXT Only»"], fill="#f0fdf4", stroke="#16a34a", size=13.5, subsize=12)
    s.line(290, 160, 340, 160, stroke="#9333ea")
    s.line(595, 160, 645, 160, stroke="#16a34a")
    s.box(95, 255, 340, 90, ["Reference Voltage VREF (слайд 05)", "«служит ему опорным напряжением» (4261.78)", "Точка отсчёта уровней сигналов"], fill="#e0f2fe", stroke="#0284c7", size=13, subsize=12)
    s.box(505, 255, 340, 90, ["Связь с слайдом 16 и слайдом 17", "PS: MGT через Linear Regulator;", "ферриты — и для Reference voltages!"], fill="#fef3c7", stroke="#d97706", size=13, subsize=12)
    D[s.sid] = s.render()

    # ---- CH 3 ----
    s = SVG("budget_methods", 960, 430, "Три способа узнать потребление FPGA — из речи лектора")
    s.title_band("Три пути получения таблицы напряжений и токов", "Пересказ речи со стартами точных строк SRT (учебная схема)")
    s.box(35, 98, 275, 130, ["1. XPE Spreadsheets", "Excel с сайта производителя", "До готового проекта!", "Прикидываем с FPGA-спецами:", "триггеры, память, LUT"], fill="#dbeafe", stroke="#1d4ed8", size=14, subsize=12)
    s.box(345, 98, 275, 130, ["2. Power Analyzer", "Инструмент внутри CAD FPGA", "«Как только у него есть код»", "Считает нужные напряжения", "и токи компонента"], fill="#e0f2fe", stroke="#0284c7", size=14, subsize=12)
    s.box(655, 98, 275, 130, ["3. Отладочная плата", "Тот же кристалл FPGA", "«получить или купить у", "производителя»", "Реальные измерения токов"], fill="#dcfce7", stroke="#16a34a", size=14, subsize=12)
    for x in (172, 482, 792):
        s.line(x, 230, x, 272, stroke="#334155", sw=2.4)
    s.line(172, 272, 792, 272, stroke="#334155", sw=2.4, arrow=False)
    s.line(482, 272, 482, 300, stroke="#334155", sw=2.6)
    s.box(275, 302, 415, 78, ["Таблица напряжений и токов", "«когда я знаю, какое напряжение и какой ток»", "— можно брать БП 220 → 12 В"], fill="#fffbeb", stroke="#d97706", size=15, subsize=12.5)
    s.t(40, 414, "Старты строк SRT: XPE — 3739.38 и 3765.74 с · Power Analyzer — 3793.00 с · Отладочная плата — 3822.00 с.", size=11.5, fill="#475569")
    D[s.sid] = s.render()

    # ---- CH 3 ----
    s = SVG("power_flow_12v", 960, 440, "Путь энергии: нерегулируемые 12 В → точки нагрузки DC/DC → домены")
    s.title_band("От разъёма питания к доменам FPGA (наш учебный пересказ речи, не рисунок JPG 04!)", "Напоминание: на самом JPG 04 напечатана только строка «Inputs: Pins Core Logic Frequencies»")
    s.box(30, 150, 200, 86, ["Разъём питания", "Нерегулируемые 12 В", "«не имеет точного значения»"], fill="#fee2e2", stroke="#dc2626", size=13, subsize=11.5)
    s.box(290, 135, 185, 115, ["Точка нагрузки", "DC-DC-преобразователь", "(POL — учебный пример)", "Преобразует 12 В"], fill="#fef3c7", stroke="#d97706", size=13, subsize=11.5)
    s.line(230, 193, 285, 193, stroke="#dc2626")
    s.box(550, 78, 180, 74, ["Ядро VCCINT", "≈1,2 В / 1 В / 0,9 В", "(напряжение речи)"], fill="#ffedd5", stroke="#ea580c", size=13, subsize=11)
    s.box(550, 185, 180, 74, ["Банк IO 3,3 В", "VCCO банка памяти", "и банк IO 1,8 В"], fill="#e0f2fe", stroke="#0284c7", size=13, subsize=11)
    s.box(550, 292, 180, 74, ["Для 2,5 В шины", "VCCAUX (слайд 05", "Spartan-6)"], fill="#f0fdf4", stroke="#16a34a", size=13, subsize=11)
    s.path("M 475 175 L 515 175 L 515 115 L 545 115", stroke="#d97706")
    s.line(475, 222, 545, 222, stroke="#d97706")
    s.path("M 475 222 L 515 222 L 515 329 L 545 329", stroke="#d97706")
    s.box(765, 165, 170, 150, ["Отдельные домены", "MGT → свой чистый", "LDO / регулятор", "Опорный VREF →", "малошумный канал"], fill="#f3e8ff", stroke="#7c3aed", size=12, subsize=11.5)
    s.t(35, 405, "Строки SRT: 4286.32 — про нерегулируемые 12 В с разъёма; 4304.80 — про раздачу 12 В на несколько точек DC-DC.", size=11.5, fill="#475569")
    D[s.sid] = s.render()

    # ---- CH 3 ----
    s = SVG("power_share_calc", 940, 390, "Бюджет шины 12 В считается через мощность, а не сложением ампер")
    s.title_band("Учебная модель пересчёта токов на общей магистрали 12 В (инженерная формула)", "Пример из задачи главы: P_out = 35,2 Вт, η = 0,8, магистраль 12 В")
    s.box(40, 105, 250, 78, ["Три выходные нагрузки", "1,2 В·10 А = 12 Вт", "2,5 В·4 А = 10 Вт"], fill="#f8fafc", stroke="#475569", size=13, subsize=12)
    s.t(58, 207, "3,3 В·4 А = 13,2 Вт", size=12, fill="#0f172a", bold=True)
    s.box(350, 112, 245, 85, ["Сумма выходной мощности", "P_out = 35,2 Вт", "Не 10 + 4 + 4 ампера!"], fill="#e0f2fe", stroke="#0284c7", size=13, subsize=12)
    s.line(290, 150, 345, 150, stroke="#0284c7")
    s.box(655, 112, 250, 85, ["Делим на КПД η = 0,8", "P_in = 35,2 / 0,8 = 44 Вт", "Потери DC/DC съедают мощность"], fill="#fef3c7", stroke="#d97706", size=13, subsize=11.5)
    s.line(595, 150, 650, 150, stroke="#d97706")
    s.box(195, 255, 265, 88, ["Средний ток в шине 12 В", "I = P_in / 12 = 44 / 12", "≈ 3,67 А"], fill="#dcfce7", stroke="#16a34a", size=14, subsize=13)
    s.box(505, 255, 300, 88, ["С запасом 20 % для бюджета", "P_резерв = 44·1,2 = 52,8 Вт", "I_резерв = 4,4 А при 12 В"], fill="#f0fdf4", stroke="#15803d", size=14, subsize=12)
    s.path("M 780 197 L 780 228 L 320 228 L 320 250", stroke="#16a34a")
    D[s.sid] = s.render()

    # ---- CH 4 ----
    s = SVG("ldo_reg", 960, 440, "Линейный стабилизатор LDO: проходной транзистор и обратная связь")
    s.title_band("Как работает LDO — схема по смыслу речи и плашек слайда 08", "Физическая модель; плашки «Low Current», «Low V_IN ➜ V_OUT Ratio», «Low Noise» — с JPG 08")
    s.t(42, 108, "VIN", size=20, bold=True, fill="#1d4ed8")
    s.r(32, 118, 80, 16, fill="#3b82f6", stroke="#1d4ed8", rx=3)
    s.line(112, 126, 225, 126, stroke="#1d4ed8", sw=4, arrow=False)
    s.r(225, 94, 165, 64, fill="#fde68a", stroke="#d97706", rx=10)
    s.t(307, 121, "Проходной транзистор", size=13, fill="#78350f", bold=True, anchor="middle")
    s.t(307, 143, "транзистор гасит разницу", size=11, fill="#78350f", anchor="middle")
    s.line(390, 126, 590, 126, stroke="#d97706", sw=4, arrow=False)
    s.t(565, 110, "VOUT", size=20, bold=True, fill="#ea580c")
    s.c(490, 126, 5, fill="#d97706", stroke="#d97706")
    # resistor & fb
    s.path("M 490 126 L 490 195", stroke="#475569", arrow=False)
    s.r(473, 195, 34, 62, fill="#f1f5f9", stroke="#334155", rx=4)
    s.t(515, 228, "делитель", size=11, fill="#475569")
    s.path("M 490 257 L 490 295", stroke="#475569", arrow=False)
    # opamp triangle
    s.poly([(585, 215), (585, 285), (650, 250), (585, 215)], fill="#e0f2fe", stroke="#0284c7", sw=2)
    s.t(595, 245, "−", size=16, fill="#0284c7", bold=True)
    s.t(595, 275, "+", size=16, fill="#0284c7", bold=True)
    s.t(655, 237, "Vref", size=12, fill="#0284c7", bold=True)
    s.path("M 490 295 L 528 295 L 528 260 L 580 260", stroke="#0284c7", arrow=True)
    s.path("M 650 250 L 720 250 L 720 190 L 307 190 L 307 162", stroke="#0284c7", arrow=True)
    s.t(545, 175, "обратная связь стабилизирует Vout (SRT 5747.88)", size=11.5, fill="#0369a1")
    s.box(770, 165, 155, 78, ["Нагрузка", "Ток Iload", "LDO даёт Vout"], fill="#dcfce7", stroke="#16a34a", size=13, subsize=11)
    s.line(590, 126, 765, 126, stroke="#ea580c", sw=4, arrow=True)
    s.box(30, 315, 290, 90, ["Тепло (модель закона)", "P_тепл = (Vin − Vout) · Iload", "«вся нагрузка ложится на транзистор»"], fill="#fee2e2", stroke="#dc2626", size=13, subsize=11.5)
    s.box(340, 315, 290, 90, ["Условие запаса dropout", "Vin должно быть больше Vout!", "Учебная речь: 3,3 В + 0,3 В = 3,6 В"], fill="#fef3c7", stroke="#d97706", size=13, subsize=11.5)
    s.box(650, 315, 285, 90, ["Когда выбирают LDO (JPG 08)", "Low Current · Low Noise", "Low V_IN ➜ V_OUT Ratio"], fill="#dcfce7", stroke="#16a34a", size=13, subsize=12)
    D[s.sid] = s.render()

    # ---- CH 4 ----
    s = SVG("efficiency_ldo", 940, 360, "Вывод формулы КПД LDO со слайда 09")
    s.title_band("Почему на слайде 09 напечатано «LDO efficiency = (Vout / Vin) × 100%»", "Надписи кадра JPG 09 (стр. 39) и объяснение речи (ключ речи eff_ldo)")
    s.box(30, 95, 290, 100, ["Общее определение", "η = (Pout / Pin) × 100 %", "= (Vout·Iout / Vin·Iin) · 100 %"], fill="#eef2ff", stroke="#4338ca", size=14, subsize=12.5)
    s.box(365, 95, 245, 100, ["Шаг со слайда (маркер)", "«Iout=Iin➜»", "ток входа ≈ току выхода"], fill="#fef3c7", stroke="#d97706", size=14, subsize=13)
    s.line(320, 145, 360, 145, stroke="#4338ca")
    s.box(655, 95, 255, 100, ["Итоговая строка кадра", "LDO efficiency =", "(Vout / Vin) × 100%"], fill="#dcfce7", stroke="#16a34a", size=14, subsize=14)
    s.line(610, 145, 650, 145, stroke="#16a34a")
    s.t(40, 236, "Пример расчёта (учебная модель): Vin = 5 В → Vout = 3,3 В даёт η ≈ 3,3/5 = 66 %, а 33 % (около 1,7 В перепада) уходит в тепло!", size=13, fill="#0f172a", bold=True)
    s.t(40, 266, "Сравните с 3,6 В на входе (3,3 В + 0,3 В dropout): η ≈ 3,3/3,6 = 91,7 % — именно поэтому важно малое отношение V_IN/V_OUT!", size=13, fill="#166534")
    s.t(40, 302, "Тонкость набора кадра: в строке «(Vo*Iout/Vi*Iin)*100» в скобках нет скобок вокруг знаменателя «Vi*Iin» — мы читаем его как Vi·Iin.", size=11.5, fill="#64748b")
    D[s.sid] = s.render()

    # ---- CH 4 ----
    s = SVG("buck_pwm_d", 960, 420, "Принцип рубления напряжения (PWM) — речь «5, 0, 5, 0»")
    s.title_band("Импульсный понижающий принцип: среднее напряжение задаётся долей времени", "Из речи лектора (SRT 9996.00, 10001.00 и ключ buck_duty_var). Vout = D·Vin — идеальная модель CCM")
    # Three waveforms
    labels = [
        ("Скважность D = 50 % («50-процентный»)", 0.5, "среднее = 0,5 · 5 В = 2,5 В", "#0284c7"),
        ("Скважность D ≈ 30 % (меньше доля «1»)", 0.3, "среднее = 0,3 · 5 В = 1,5 В (меньше 2,5!)", "#d97706"),
        ("Скважность D ≈ 70 % (больше доля «1»)", 0.7, "среднее = 0,7 · 5 В = 3,5 В (больше 2,5!)", "#16a34a"),
    ]
    for i, (title, d, res, col) in enumerate(labels):
        y0 = 100 + i * 100
        s.t(35, y0 - 10, title, size=13, bold=True, fill=col)
        # plot box x 40..480, low y = y0+45, high y = y0+10
        s.line(40, y0 + 45, 480, y0 + 45, stroke="#94a3b8", sw=1, arrow=False)
        t_len = 100
        for k in range(4):
            x = 40 + k * t_len
            s.poly([(x, y0 + 45), (x, y0 + 12), (x + t_len * d, y0 + 12), (x + t_len * d, y0 + 45), (x + t_len, y0 + 45)], fill="none", stroke=col, sw=2.5)
        # average dashed
        avg_y = y0 + 45 - (45 - 12) * d
        s.line(40, avg_y, 480, avg_y, stroke="#dc2626", sw=1.8, arrow=False, dash="6,4")
        s.box(520, y0, 400, 52, [res, "Красный пунктир — среднее напряжение (после LC)"], fill="#f8fafc", stroke=col, size=13, subsize=11.5)
    s.t(40, 405, "В речи пример лектора с напряжением 5 В и долей 1/2 даёт 2,5 В — его можно увидеть и в титрах, и в нашем виджете Buck.", size=11.5, fill="#475569")
    D[s.sid] = s.render()

    # ---- CH 4 ----
    s = SVG("buck_flywheel_sch", 960, 490, "Структурная схема по смыслу JPG 11 Fig. 3.1.1 Buck Converter")
    s.title_band("По блокам JPG 11 (стр. 80, «Fig. 3.1.1 The Buck Converter» — learnabout-electronics.org)", "Слева на кадре AC Input и диодный мост! Ниже — наша функциональная схема узлов блоков")
    s.box(25, 112, 150, 76, ["AC Input", "(переменный ток)"], fill="#fee2e2", stroke="#dc2626", size=14, subsize=12)
    s.box(205, 100, 195, 100, ["Rectifier & Reservoir", "Capacitor", "диодный мост (4 диода)", "+ накопительный C"], fill="#fef3c7", stroke="#d97706", size=12.5, subsize=11.5)
    s.box(440, 110, 165, 80, ["Switching", "Transistor", "«20kHz» на кадре"], fill="#dbeafe", stroke="#1d4ed8", size=14, subsize=12)
    s.line(175, 150, 200, 150, stroke="#dc2626")
    s.line(400, 150, 435, 150, stroke="#b45309")
    # Flywheel branch & L1
    s.line(605, 150, 665, 150, stroke="#1d4ed8", arrow=False)
    # diode D1 to ground rail
    s.line(635, 150, 635, 212, stroke="#16a34a", sw=2.5, arrow=False)
    s.r(620, 212, 30, 40, fill="#dcfce7", stroke="#16a34a", rx=5)
    s.t(660, 236, "D1 (маховый диод)", size=11, fill="#15803d", bold=True)
    s.line(635, 252, 635, 295, stroke="#16a34a", arrow=False)
    # coil L1 horizontal
    s.box(665, 126, 95, 48, ["L1", "катушка"], fill="#e0f2fe", stroke="#0284c7", size=13, subsize=10)
    s.line(650, 150, 665, 150, stroke="#1d4ed8", arrow=False)
    s.line(760, 150, 820, 150, stroke="#0284c7", arrow=False)
    s.box(820, 108, 115, 84, ["Load", "нагрузка", "+ C1"], fill="#dcfce7", stroke="#16a34a", size=13, subsize=11)
    # ground return rail
    s.line(95, 188, 95, 295, stroke="#475569", sw=1.8, arrow=False)
    s.line(95, 295, 875, 295, stroke="#475569", sw=1.8, arrow=False)
    s.line(877, 192, 877, 295, stroke="#475569", sw=1.8, arrow=False)
    s.t(380, 315, "Общий обратный провод цепи (ноль относительно нижней шины)", size=11, fill="#475569", anchor="middle")
    s.t(680, 88, "Flywheel Circuit", size=13, fill="#15803d", bold=True, anchor="middle")
    # two mini plots
    s.box(40, 338, 420, 122, ["«Output Without Flywheel»", "Без маховой цепи выход пульсирует с провалами до 0 —", "в паузах ключа (0) нагрузке неоткуда брать энергию"], fill="#fff1f2", stroke="#e11d48", size=13, subsize=12)
    s.poly([(65, 440), (65, 405), (105, 405), (105, 440), (145, 440), (145, 405), (185, 405), (185, 440), (225, 440), (225, 405), (265, 405), (265, 440), (305, 440), (305, 405), (345, 405)], fill="none", stroke="#e11d48", sw=2)
    s.box(500, 338, 425, 122, ["«Output With Flywheel»", "Катушка L1 поддерживает ток через D1, конденсатор C1 сглаживает", "— на кадре практически ровная линия (инженерная интерпретация)"], fill="#f0fdf4", stroke="#16a34a", size=13, subsize=11.5)
    s.line(530, 412, 905, 412, stroke="#16a34a", sw=4, arrow=False)
    D[s.sid] = s.render()

    # ---- CH 4 ----
    s = SVG("realization_pol_bus", 960, 440, "Концепция «Backplane DC Bus → Unregulated Bus Converter → POL 1…n» (слайды 06 и 14)")
    s.title_band("Одинаковая схема на файлах 06 и 14 (оба — стр. 33 «Power Supply Concept (I)»)", "Различие между JPG 06 и JPG 14 — в окне веб-камеры (на 06 мужчина с седой бородой, на 14 — лектор Moshe Dvilansky)")
    s.box(25, 90, 175, 80, ["Backplane DC Bus", "шина постоянного", "тока стойки"], fill="#e0f2fe", stroke="#0284c7", size=13, subsize=12)
    s.box(255, 90, 225, 80, ["Unregulated Bus", "Converter", "(нерегулируемый узел)"], fill="#fef3c7", stroke="#d97706", size=13, subsize=12)
    s.line(200, 130, 250, 130, stroke="#0284c7")
    s.box(540, 65, 135, 60, ["POL 1", "регулятор"], fill="#dbeafe", stroke="#1d4ed8", size=13, subsize=11)
    s.box(770, 65, 150, 60, ["Load 1", "нагрузка 1"], fill="#dcfce7", stroke="#16a34a", size=13, subsize=11)
    s.box(540, 145, 135, 60, ["POL 2", "регулятор"], fill="#dbeafe", stroke="#1d4ed8", size=13, subsize=11)
    s.box(770, 145, 150, 60, ["Load 2", "нагрузка 2"], fill="#dcfce7", stroke="#16a34a", size=13, subsize=11)
    s.box(540, 225, 135, 60, ["POL n", "регулятор"], fill="#dbeafe", stroke="#1d4ed8", size=13, subsize=11)
    s.box(770, 225, 150, 60, ["Load n", "нагрузка n"], fill="#dcfce7", stroke="#16a34a", size=13, subsize=11)
    s.t(440, 215, "…", size=28, bold=True, fill="#64748b", anchor="middle")
    s.path("M 480 130 L 512 130 L 512 95 L 535 95", stroke="#1d4ed8")
    s.line(512, 130, 535, 175, stroke="#1d4ed8")
    s.path("M 512 175 L 512 255 L 535 255", stroke="#1d4ed8")
    s.line(675, 95, 765, 95, stroke="#16a34a")
    s.line(675, 175, 765, 175, stroke="#16a34a")
    s.line(675, 255, 765, 255, stroke="#16a34a")
    # subtext from slide 07
    s.box(30, 330, 900, 85, ["На JPG 07 «Realization Overview» (стр. 35) рядом даются другие подходы:", "«AC/DC»: 12 V … 5 V (3.3 V) · External (plug-in) or on board (module); «DC/DC» — Switched or linear regulators (LDO) / Central power supply; POL: «Avoids losses (resistance, voltage drop)»; «Single device» — Requires external MOSFETs."], fill="#f8fafc", stroke="#475569", size=12.5, subsize=11)
    D[s.sid] = s.render()

    return D
