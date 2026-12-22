# -*- coding: utf-8 -*-
"""9 SVG diagrams for chapters 8..10 (DIAG_C)."""
from svg_lib import SVG


def build_diag_c():
    D = {}

    # ---- CH 8 ----
    s = SVG("pm2_block", 960, 430, "Power Manager II — Lattice Semiconductor (JPG 20)")
    s.title_band("Power Manager II — слайд 20 (стр. 62), логотип «LATTICE SEMICONDUCTOR»", "Структурное резюме функций с кадра (не путать «Multisim» из сбойного ASR на 7963.32 с с фирмой Lattice на кадре!)")
    s.box(35, 95, 380, 86, ["Power control:", "Monitor and control up to 12 power supplies", "«напряжения… up to 12 power supplies»"], fill="#e0f2fe", stroke="#0284c7", size=13, subsize=11.5)
    s.box(500, 95, 425, 86, ["Реакция на неисправность: < 65 µs", "«respond to faults in <65 µs to protect on-board", "flash memory from corruption»"], fill="#fee2e2", stroke="#dc2626", size=13, subsize=12)
    # functions 7 chips
    funcs = ["hot-swap controllers", "power supply OR'ing", "sequencing", "voltage monitoring", "reset generation", "trimming", "margining"]
    for i, f in enumerate(funcs):
        col = i % 4
        row = i // 4
        x = 35 + col * 226
        y = 205 + row * 56
        w = 212
        s.box(x, y, w, 44, f, fill="#dcfce7" if i == 2 else "#f8fafc", stroke="#16a34a" if i == 2 else "#64748b", tc="#14532d" if i == 2 else "#1e293b", size=12.5)
    s.t(490, 322, "(Всё это перечислено в одной строке кадра после слова «integrates»: «…and more.»)", size=11, fill="#64748b", anchor="middle")
    s.box(35, 338, 425, 70, ["Design made simple", "PAC-Designer software supports the Power Manager II"], fill="#eef2ff", stroke="#4338ca", size=13, subsize=12)
    s.box(500, 338, 425, 70, ["Reduce BOM costs", "Снижение стоимости спецификации изделия (BOM)"], fill="#fef3c7", stroke="#d97706", size=13, subsize=12)
    D[s.sid] = s.render()

    # ---- CH 8 ----
    s = SVG("mic68200_pins", 980, 560, "Точная геометрия символа U1 на JPG 21 и колонки таблицы заказа")
    s.title_band("Символ U1 на JPG 21 (стр. 65) — внимание на расположение надписей и штрихов!", "Перерисовка строго по надписям символа слайда 21 (не распиновка полного корпуса 10 выводов!)")
    # White box symbol
    bx, by, bw, bh = 300, 100, 330, 300
    s.r(bx, by, bw, bh, fill="#ffffff", stroke="#0f172a", sw=2.5, rx=2)
    s.t(bx + bw/2, by + 34, "MIC68200-1.5YML", size=15, fill="#0f172a", bold=True, anchor="middle")
    s.t(bx + bw/2, by + 115, "U1", size=24, fill="#0f172a", bold=True, anchor="middle")
    s.t(bx + bw/2, by + 148, "Master", size=18, fill="#0f172a", bold=True, anchor="middle")
    # Left pins IN, EN, RC with external ticks on left
    left_pins = [("IN", 190), ("EN", 235), ("RC", 280)]
    for nm, yy in left_pins:
        s.t(bx + 24, yy + 6, nm, size=16, fill="#0f172a", bold=True)
        s.line(bx - 26, yy, bx, yy, stroke="#0f172a", sw=2.5, arrow=False)
    # Right pin OUT upper
    s.t(bx + bw - 58, 190 + 6, "OUT", size=16, fill="#0f172a", bold=True)
    s.line(bx + bw, 190, bx + bw + 26, 190, stroke="#0f172a", sw=2.5, arrow=False)
    # Bottom row labels DELAY GND POR inside
    s.t(bx + 42, by + bh - 22, "DELAY", size=14, fill="#0f172a", bold=True)
    s.t(bx + 162, by + bh - 22, "GND", size=14, fill="#0f172a", bold=True)
    s.t(bx + 268, by + bh - 22, "POR", size=14, fill="#0f172a", bold=True)
    # External bottom tick under GND (down from bottom edge)
    s.line(bx + 172, by + bh, bx + 172, by + bh + 28, stroke="#0f172a", sw=2.5, arrow=False)
    # External right tick at level of bottom row (next to POR)
    s.line(bx + bw, by + bh - 28, bx + bw + 26, by + bh - 28, stroke="#0f172a", sw=2.5, arrow=False)
    # Mark NO left tick at DELAY height with dashed red note
    s.line(24, by + bh - 28, 172, by + bh - 28, stroke="#ef4444", sw=1.2, arrow=False, dash="3,3")
    s.t(22, by + bh - 36, "Слева напротив DELAY штриха НЕТ!", size=11, fill="#dc2626", bold=True)
    # Side annotations
    s.box(675, 115, 285, 108, ["Почему важна геометрия?", "Это упрощённый учебный символ слайда,", "на котором нет пинов «FB» и номеров ножек.", "Для топологии берут footprint даташита!"], fill="#fffbeb", stroke="#d97706", size=12.5, subsize=11)
    s.box(675, 248, 285, 130, ["Штрихи по кадру:", "• слева 3 штриха у IN, EN, RC", "• справа вверху 1 у OUT", "• внизу 1 штрих вниз под GND", "• справа 1 боковой штрих на уровне", "  нижнего ряда (около POR)"], fill="#e0f2fe", stroke="#0284c7", size=12, subsize=11)
    # Mini table summary at bottom
    s.r(20, 465, 940, 80, fill="#f8fafc", stroke="#475569", rx=8)
    s.t(35, 488, "Таблица «Ordering Information» на JPG 21 — 6 строк, колонки: Part Number | Marking Code | Output Current | Voltage* | Junction Temp. Range | Package**:", size=11, bold=True, fill="#0f172a")
    s.t(35, 512, "• MIC68200-1.2YML (ZC12, 1.2V) · -1.5YML (ZC15, 1.5V) · -1.8YML (ZC18, 1.8V) · -2.5YML (ZC25, 2.5V) · -3.3YML (ZC33, 3.3V)", size=11, fill="#1e293b")
    s.t(35, 532, "• MIC68200YML (ZAAA, ADJ) — во всех строках Output Current «2.0A», Temp «–40°C to +125°C», Package «PB-Free 10-Pin 3x3 MLF®»", size=10.5, fill="#1e293b")
    D[s.sid] = s.render()

    # ---- CH 8 ----
    s = SVG("seq_en_por", 980, 500, "Цепочка последовательного включения через EN и сигналы POR (по логике речи)")
    s.title_band("Логика связки EN ← POR предыдущей ступени (учебная модель решения классной задачи)", "Не универсальный закон FPGA! Цель «3,3 → 2,5 → 1,8» взята из условия JPG 22")
    # 5V source
    s.box(30, 85, 160, 55, ["Source is 5 V", "общий источник (JPG 22)"], fill="#fee2e2", stroke="#dc2626", size=13, subsize=10.5)
    s.line(190, 112, 950, 112, stroke="#dc2626", sw=3, arrow=False)
    # 3 stages horizontally
    stages = [
        (35, "Ступень 1", "MIC68200-3.3YML", "Выход 3,3 В", "EN1: разрешено стартовать первым"),
        (355, "Ступень 2", "MIC68200-2.5YML", "Выход 2,5 В", "EN2: ждёт готовности POR1"),
        (675, "Ступень 3", "MIC68200-1.8YML", "Выход 1,8 В", "EN3: ждёт готовности POR2"),
    ]
    for x, st, part, out, note in stages:
        s.box(x, 175, 270, 125, [st, part, out], fill="#ffffff", stroke="#1d4ed8", size=14, subsize=13)
        s.t(x + 22, 175 + 95, "пин IN", size=10.5, fill="#64748b")
        s.t(x + 150, 175 + 95, "пины EN, POR", size=10.5, fill="#64748b")
        # IN branch from 5V rail
        s.path(f"M {x+35} 112 L {x+35} 170", stroke="#dc2626")
        s.t(x + 135, 330, note, size=11, fill="#334155")
    # POR1 to EN2 with pull-up symbol & label
    s.path("M 290 250 L 325 250 L 325 385 L 480 385 L 480 305", stroke="#16a34a", sw=2.5)
    s.r(470, 346, 20, 36, fill="#fef3c7", stroke="#d97706", rx=3)
    s.t(500, 368, "pull-up (R)", size=11, fill="#92400e", bold=True)
    s.path("M 325 250 L 325 130", stroke="#94a3b8", arrow=False)
    # POR2 to EN3
    s.path("M 610 250 L 640 250 L 640 405 L 800 405 L 800 305", stroke="#16a34a", sw=2.5)
    s.r(790, 366, 20, 36, fill="#fef3c7", stroke="#d97706", rx=3)
    s.t(820, 388, "pull-up (R)", size=11, fill="#92400e", bold=True)
    s.box(35, 420, 910, 64, ["Два правила из речи: 1) Open Drain только тянет к нулю — без pull-up высокий уровень плывёт (8913.28, 8922.36). 2) Максимум на пине: «Vcc плюс 0,3 вольта» (8815.80) — проверяйте Vcc именно того чипа, на чей EN подаёте линию!"], fill="#fef3c7", stroke="#d97706", size=12)
    D[s.sid] = s.render()

    # ---- CH 9 ----
    s = SVG("osc_choices", 960, 400, "Три варианта источников тактирования из речи лектора (JPG 23)")
    s.title_band("Откуда берётся тактовый сигнал — обсуждение на слайде «Clock Introduction»", "Баннер JPG 23 «Clock Introduction» (стр. 67), на кадре два 4-контактных генератора с металлической крышкой")
    s.box(35, 100, 275, 145, ["Кварцевый резонатор", "«с двумя выводами»", "Подключается к двум выводам", "компонента + конденсаторы", "(SRT 9053.30, 9063.16)"], fill="#e0f2fe", stroke="#0284c7", size=14, subsize=12)
    s.box(345, 100, 275, 145, ["Готовый осциллятор (XO)", "«обычно с четырьмя выводами»", "Фото двух SMD-корпусов на JPG 23", "Может быть с дифф. выходами", "LVDS — «меньше джиттер»"], fill="#dcfce7", stroke="#16a34a", size=14, subsize=12)
    s.box(655, 100, 275, 145, ["Кварц + синтезатор (PLL)", "Умножитель частоты:", "«принимает относительно", "низкую частоту» → выдаёт", "«более высокую»"], fill="#f3e8ff", stroke="#9333ea", size=14, subsize=12)
    s.box(95, 285, 770, 88, ["Осторожность — главное правило!", "Лектор на 9035.74: «С ним нужно быть осторожным, потому что он создаёт шум.»", "А на JPG 26 позже скажут прямо: «Clock is often a very strong aggressor»."], fill="#fffbeb", stroke="#d97706", size=14, subsize=12)
    D[s.sid] = s.render()

    # ---- CH 9 ----
    s = SVG("sync_schemes", 980, 480, "System Synchronous (JPG 24) против Source Synchronous")
    s.title_band("Два способа доставки такта — структура JPG 24 (стр. 70) и речи", "Слева — упрощённый смысл source-synchronous; справа — блоки по кадру System Synchronous Clocking")
    # left half simplified
    s.r(20, 84, 310, 345, fill="#f8fafc", stroke="#9333ea", sw=1.5, rx=14)
    s.t(175, 110, "Source Synchronous", size=14, fill="#7e22ce", bold=True, anchor="middle")
    s.t(175, 128, "речь: «сурсинхронный» (9127.58)", size=11, fill="#7e22ce", anchor="middle")
    s.box(42, 175, 110, 90, ["Чип 1", "даёт данные", "И КЛОК"], fill="#f3e8ff", stroke="#9333ea", size=12, subsize=11)
    s.box(205, 175, 105, 90, ["Чип 2", "принимает", "данные+клок"], fill="#f3e8ff", stroke="#9333ea", size=12, subsize=11)
    s.line(152, 202, 200, 202, stroke="#2563eb", arrow=True)
    s.t(176, 196, "данные", size=10, fill="#2563eb", anchor="middle")
    s.line(152, 245, 200, 245, stroke="#16a34a", arrow=True)
    s.t(176, 264, "клок", size=10, fill="#16a34a", anchor="middle")
    s.box(38, 305, 274, 100, ["Смысл: такт идёт вместе", "со своими данными", "от одного источника", "(модель по речи)"], fill="#ffffff", stroke="#c084fc", size=12, subsize=11)
    # right half JPG 24 layout
    s.r(350, 84, 610, 345, fill="#ffffff", stroke="#1d4ed8", sw=1.8, rx=14)
    s.t(655, 110, "System Synchronous (баннер JPG 24)", size=14, fill="#1e40af", bold=True, anchor="middle")
    s.c(378, 200, 9, fill="#e2e8f0", stroke="#0f172a")
    s.t(378, 185, "клок", size=10, anchor="middle")
    # two green triangles buffers
    s.poly([(412, 155), (412, 195), (444, 175), (412, 155)], fill="#22c55e", stroke="#15803d", sw=1.5)
    s.poly([(412, 290), (412, 330), (444, 310), (412, 290)], fill="#22c55e", stroke="#15803d", sw=1.5)
    s.line(387, 200, 402, 200, stroke="#0f172a", arrow=False)
    s.line(402, 175, 412, 175, stroke="#0f172a", arrow=False)
    s.path("M 402 200 L 402 175 L 412 175", stroke="#0f172a", arrow=False)
    s.path("M 402 200 L 402 310 L 412 310", stroke="#0f172a", arrow=False)
    # Modules A and B
    s.r(475, 135, 200, 110, fill="#eff6ff", stroke="#2563eb", sw=2, rx=8)
    s.t(575, 154, "Place and Routed Module - A", size=9.5, fill="#1e40af", bold=True, anchor="middle")
    s.box(510, 166, 130, 62, ["Flip Flop"], fill="#ffffff", stroke="#1d4ed8", size=12)
    s.r(765, 195, 185, 110, fill="#eff6ff", stroke="#2563eb", sw=2, rx=8)
    s.t(857, 214, "Place and Routed Module - B", size=9.5, fill="#1e40af", bold=True, anchor="middle")
    s.box(795, 226, 125, 62, ["Flip Flop"], fill="#ffffff", stroke="#1d4ed8", size=12)
    # CLK-S path
    s.path("M 444 175 L 508 175", stroke="#16a34a")
    s.t(472, 168, "CLK-S", size=11, fill="#15803d", bold=True, anchor="middle")
    # CLK-D long path under module A
    s.path("M 444 310 L 785 310 L 785 250 L 792 250", stroke="#16a34a")
    s.t(620, 326, "CLK-D (идёт длинной дорогой снизу под модулем A)", size=11, fill="#15803d", bold=True, anchor="middle")
    # Cloud & Q->D
    s.add('<ellipse cx="718" cy="246" rx="42" ry="28" fill="#f8fafc" stroke="#64748b" stroke-dasharray="4,3"/>')
    s.t(718, 250, "логика", size=10, fill="#475569", anchor="middle")
    s.line(640, 196, 638, 222, stroke="#1e293b", arrow=False)
    s.line(638, 222, 795, 246, stroke="#1e293b", arrow=True)
    s.t(662, 212, "данные", size=10, fill="#0f172a", bold=True)
    s.t(450, 365, "На JPG 24: общий клок раздаётся каждому модулю по своим цепям,", size=11.5, fill="#1e40af")
    s.t(450, 385, "а данные передаются отдельно по линии между триггерами.", size=11.5, fill="#1e40af")
    D[s.sid] = s.render()

    # ---- CH 9 ----
    s = SVG("setup_hold_tco", 960, 440, "Setup, Hold и Clock to Output — временные диаграммы")
    s.title_band("Почему данные должны «созреть» до фронта клока и не меняться после него", "Учебная диаграмма по объяснению лектора (речь 9190–9361 с)")
    # Waveform D (data) top, CLK mid, Q bottom
    s.t(25, 118, "Данные", size=12, bold=True, fill="#1d4ed8")
    s.t(25, 136, "D-in", size=11, fill="#1d4ed8")
    # Data changes at x=220, stable after from 220 to 560, then changes at 620 (too late? keep stable inside window!)
    s.poly([(40, 90), (180, 90), (210, 115), (460, 115), (485, 90), (850, 90)], stroke="#1d4ed8", sw=2.5)
    # Clock edge at x=380
    clk_x = 380
    s.t(25, 226, "Клок", size=12, bold=True, fill="#15803d")
    s.poly([(40, 240), (250, 240), (250, 198), (380, 198), (380, 240), (510, 240), (510, 198), (640, 198), (640, 240), (860, 240)], stroke="#16a34a", sw=2.5)
    # highlight clock rising at x=380 (make explicit single big rising arrow)
    s.line(380, 245, 380, 192, stroke="#dc2626", sw=2.5, arrow=True)
    # T-setup window [250..380], T-hold [380..510]
    s.r(250, 62, 130, 200, fill="#fef3c7", stroke="#d97706", sw=1.2, rx=6, opacity=0.28)
    s.r(380, 62, 130, 200, fill="#fee2e2", stroke="#dc2626", sw=1.2, rx=6, opacity=0.28)
    s.t(315, 78, "T-setup (до фронта)", size=12, fill="#92400e", bold=True, anchor="middle")
    s.t(445, 78, "T-hold (после фронта)", size=12, fill="#b91c1c", bold=True, anchor="middle")
    # Q output clock-to-output
    s.t(25, 338, "Выход Q", size=12, bold=True, fill="#7e22ce")
    s.poly([(40, 355), (422, 355), (422, 310), (552, 310), (552, 355), (682, 355), (682, 310), (860, 310)], stroke="#9333ea", sw=2.5)
    s.line(380, 265, 380, 340, stroke="#64748b", sw=1.2, dash="4,4", arrow=False)
    s.line(422, 340, 422, 306, stroke="#9333ea", sw=1.5, arrow=False)
    s.t(402, 288, "tCO", size=13, fill="#7e22ce", bold=True, anchor="middle")
    s.box(30, 386, 900, 44, ["Речь лектора: Clock to Output — «с момента, когда тактовый сигнал перешёл в высокий уровень, проходит определённое время, прежде чем данные появятся на выходе»"], fill="#f3e8ff", stroke="#9333ea", size=11.5)
    D[s.sid] = s.render()

    # ---- CH 9 ----
    s = SVG("clock_win_jpg25", 960, 430, "Модель окна 10 нс на слайде 25 (упрощённая модель лектора)")
    s.title_band("Рукописный пример лектора на JPG 25 (стр. 70) — учебная модель «на пальцах»", "Лектор сам честно говорит: «Сейчас я просто придумываю для вас числа» (SRT 9674.50)")
    # horizontal timeline 0..10 ns mapped to 60..900 px (84 px per ns)
    x0, unit, ybar = 60, 84, 135
    s.r(x0, ybar, 10 * unit, 56, fill="#e0f2fe", stroke="#0284c7", sw=2, rx=6)
    # segments: Ts 1ns (0..1), J 0.5? Draw remaining 6.5 window in middle (from 1.5 to 8 ns = 6.5 ns!) labeled cleanly
    # Show Tsetup 1 ns (0..1), Hold 2 ns (8..10)? Cleaner: draw blocks in order: Tsetup 1 ns (blue), T-hold 2 ns (red), J 0.5 ns (amber), remaining 6.5 ns (green)!
    segs = [("T-setup 1 нс", 1.0, "#fca5a5", "#991b1b"), ("T-hold 2 нс", 2.0, "#fecaca", "#991b1b"), ("Джиттер J 0,5 нс", 0.5, "#fde68a", "#92400e"), ("Остаток окна 6,5 нс («6.5 ns»)", 6.5, "#bbf7d0", "#166534")]
    cur = 0.0
    for lbl, dur, bg, tc in segs:
        xx = x0 + cur * unit
        ww = dur * unit
        s.r(xx, ybar, ww, 56, fill=bg, stroke="#475569", sw=1.2, rx=2)
        s.t(xx + ww/2, ybar + 32, f"{dur:g} нс" if ww > 60 else "0,5", size=13, fill=tc, bold=True, anchor="middle")
        cur += dur
    # legend labels under segments
    lx = 35
    for lbl, dur, bg, tc in segs:
        s.r(lx, 218, 18, 14, fill=bg, stroke=tc, rx=3)
        s.t(lx + 24, 231, lbl, size=12, fill=tc, bold=True)
        lx += max(175, len(lbl) * 7.4)
    s.t(60, 104, "Период T = 10 нс при f = 100 МГц (T = 1/f = 1/(100·10⁶) с = 10 нс)", size=15, bold=True, fill="#1e3a8a")
    s.box(50, 265, 420, 112, ["Как считает лектор в этой модели", "10 нс − (1 + 2) нс − 0,5 нс = 6,5 нс", "Половина окна (по речи): ±3,25 нс"], fill="#f0fdf4", stroke="#16a34a", size=14, subsize=13)
    s.box(495, 265, 425, 112, ["Перевод времени в длину проводника на кадре", "«1ns ↔ 15cm» (рукописно внизу JPG 25)", "2 нс · 15 см/нс = 30 см («это вся моя плата»)"], fill="#eff6ff", stroke="#2563eb", size=14, subsize=12.5)
    s.t(40, 405, "Оговорка лектора (SRT 9750.84): «я уже давно не делаю таких расчётов — я просто смотрю на рекомендации производителя».", size=12, fill="#b91c1c", bold=True)
    D[s.sid] = s.render()

    # ---- CH 10 ----
    s = SVG("saturn_via", 980, 500, "Переходное отверстие (Via) по JPG 27 — окно Saturn PCB Toolkit")
    s.title_band("Via Properties в Saturn PCB Toolkit V8.45 (JPG 27 — НЕ VersaClock!)", "Значения по умолчанию, видимые на экране JPG 27: Mode «IPC-2152 with modifiers mode», Units = Imperial")
    # Left: top view circles
    cx, cy = 165, 210
    s.c(cx, cy, 80, fill="#f8fafc", stroke="#dc2626", sw=2, dash="6,4")  # ref plane opening radius = 40 mils
    s.c(cx, cy, 40, fill="#d97706", stroke="#b45309", sw=2)  # pad radius = 20 mils (20 mils at 2px/mil)
    s.c(cx, cy, 20, fill="#ffffff", stroke="#0f172a", sw=2)  # hole radius = 5 mils -> diameter 10
    s.t(cx, cy + 108, "Вид сверху (масштаб условный)", size=11, fill="#475569", anchor="middle")
    s.t(cx - 70, cy - 90, "Ref Plane Opening: 40 mil", size=11, fill="#dc2626", bold=True)
    s.t(cx + 45, cy - 35, "Via Pad: 20 mil", size=11, fill="#92400e", bold=True)
    s.t(cx + 20, cy + 5, "Hole 10", size=10, fill="#0f172a", bold=True)
    # Middle: side cross section barrel
    s.r(390, 110, 250, 20, fill="#22c55e", stroke="#15803d", rx=2)
    s.r(390, 210, 250, 20, fill="#22c55e", stroke="#15803d", rx=2)
    s.r(390, 300, 250, 20, fill="#22c55e", stroke="#15803d", rx=2)
    s.t(640, 122, "слои Cu", size=11, fill="#15803d")
    # barrel plating thickness drawn around hole
    s.r(485, 130, 60, 170, fill="#fde68a", stroke="#d97706", sw=1, rx=0)
    s.r(491, 130, 48, 170, fill="#ffffff", stroke="#475569", sw=1, rx=0)
    s.t(515, 222, "Via Height 62 mil", size=11, fill="#78350f", bold=True, anchor="middle")
    s.line(562, 130, 562, 300, stroke="#2563eb", sw=2, arrow=True)
    s.t(572, 220, "62 mils", size=12, fill="#1d4ed8", bold=True)
    s.t(450, 338, "Разрез платы: толщина меди стенки = Via Plating Thickness 1 mil", size=11, fill="#78350f")
    # Formula panel on right
    s.box(685, 95, 275, 200, ["Площадь сечения стенки", "A = π·(Rвнеш² − Rотв²)", "Rвнеш = 5 + 1 = 6 mil", "Rотв = 5 mil", "A = π·(36 − 25) = 11π", "≈ 34,56 Sq.mils!"], fill="#eff6ff", stroke="#1d4ed8", size=13, subsize=13)
    # Bottom results tiles from frame
    tiles = [
        "Via DC Resistance:\n0.00153 Ohms",
        "Via Current:\n1.9785 Amps",
        "Aspect Ratio:\n62/10 = 6.20:1",
        "Via Voltage Drop:\n3.0273 mV"
    ]
    for i, ttext in enumerate(tiles):
        parts = ttext.split("\n")
        x = 20 + i * 240
        s.box(x, 405, 225, 78, parts, fill="#f0fdf4" if i != 2 else "#fef3c7", stroke="#16a34a" if i != 2 else "#d97706", size=12, subsize=15)
    D[s.sid] = s.render()

    # ---- CH 10 ----
    s = SVG("conductor_width", 960, 430, "Ширина проводника питания и расстояние до Reference Plane в Saturn")
    s.title_band("Conductor Properties и Conductor Impedance — речь лектора (SRT 10337–10402 с)", "Учебные схемы проводника по словам лектора; значения импедансов «50 → 63» — из устного примера на экране")
    # left width comparison
    s.r(25, 86, 430, 290, fill="#f8fafc", stroke="#64748b", sw=1.5, rx=12)
    s.t(240, 112, "Ширина проводника и пропускной ток", size=13, bold=True, fill="#0f172a", anchor="middle")
    s.r(60, 135, 300, 38, fill="#d97706", stroke="#92400e", rx=2)
    s.t(365, 160, "50 mil", size=13, fill="#92400e", bold=True)
    s.t(75, 131, "«очень широкие проводники питания» (SRT 10385.36)", size=11, fill="#78350f")
    s.r(60, 215, 72, 14, fill="#d97706", stroke="#92400e", rx=2)  # 12/50 of 300 = 72 px wide; draw length representation differently below
    # Redraw to show narrower strip clearly as 12 mil relative width (height 14 vs 38) and label
    s.r(60, 210, 300, 14, fill="#d97706", stroke="#92400e", rx=2)
    s.t(365, 223, "12 mil", size=13, fill="#92400e", bold=True)
    s.box(45, 252, 385, 104, ["Длина по умолчанию: 1000 mil", "В речи: «два с половиной сантиметра»", "(инженерно 1000 mil = 25,4 мм = 2,54 см)", "Уменьшение ширины 50 → 12 mil ↓ ток!"], fill="#ffffff", stroke="#d97706", size=12, subsize=11.5)
    # right impedance distance
    s.r(485, 86, 450, 290, fill="#f8fafc", stroke="#0284c7", sw=1.5, rx=12)
    s.t(710, 112, "Расстояние до Reference Plane (импеданс)", size=13, bold=True, fill="#075985", anchor="middle")
    # Case A 10 mil
    s.r(520, 135, 150, 8, fill="#d97706", stroke="#92400e")
    s.r(520, 185, 150, 12, fill="#3b82f6", stroke="#1d4ed8")
    s.line(685, 143, 685, 183, stroke="#0284c7", arrow=True)
    s.t(692, 165, "10", size=11, fill="#0369a1", bold=True)
    s.t(595, 216, "Z ≈ 50 Ом", size=12, fill="#1e3a8a", bold=True, anchor="middle")
    # Case B 15 mil
    s.r(745, 135, 150, 8, fill="#d97706", stroke="#92400e")
    s.r(745, 206, 150, 12, fill="#3b82f6", stroke="#1d4ed8")
    s.line(910, 143, 910, 204, stroke="#dc2626", arrow=True)
    s.t(885, 176, "15", size=11, fill="#dc2626", bold=True)
    s.t(820, 237, "Z ≈ 63 Ом", size=12, fill="#b91c1c", bold=True, anchor="middle")
    s.box(500, 255, 420, 102, ["Чем больше высота H над Reference Plane,", "тем слабее электрическое поле конденсатора трассы", "→ меньше ёмкость → выше импеданс (учебный смысл!)."], fill="#ffffff", stroke="#0284c7", size=12, subsize=11)
    s.box(35, 390, 890, 32, "mil (мил, тысячная дюйма): 1 mil = 0,0254 мм — единица Imperial, выбранная в окне Saturn на кадре!", fill="#eef2ff", stroke="#4338ca", size=12)
    D[s.sid] = s.render()

    return D
