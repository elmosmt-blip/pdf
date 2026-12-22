# -*- coding: utf-8 -*-
"""9 SVG diagrams for chapters 5..7 (DIAG_B)."""
from svg_lib import SVG
import math


def build_diag_b():
    D = {}

    # ---- CH 5 ----
    s = SVG("pol_near_load", 940, 410, "Принцип Point of Load (POL) — слайд 12")
    s.title_band("Point of Load (POL) — ставим регулятор вплотную к нагрузке", "Слайд 12 (стр. 45): «Places the power supply closer to the device — Typical less than ½ inch»")
    # old long path
    s.t(35, 96, "Длинная низковольтная линия (плохо по току и падению):", size=13, bold=True, fill="#b91c1c")
    s.box(35, 112, 180, 54, ["Регулятор далеко", "от потребителя"], fill="#fee2e2", stroke="#dc2626", size=12)
    s.line(215, 139, 680, 139, stroke="#dc2626", sw=6)
    s.t(445, 129, "длинный проводник R_трассы → падение ΔU и индуктивность!", size=11.5, fill="#b91c1c", bold=True, anchor="middle")
    s.box(685, 112, 210, 54, ["Нагрузка (FPGA)", "низкое U, большой I"], fill="#fef3c7", stroke="#d97706", size=12)
    # good short path
    s.t(35, 206, "Point of Load — короткий участок (менее ½ дюйма — подпись слайда 12!):", size=13, bold=True, fill="#15803d")
    s.box(35, 222, 220, 60, ["Силовая шина платы", "(распределяется по плате)"], fill="#e0f2fe", stroke="#0284c7", size=12)
    s.line(255, 252, 575, 252, stroke="#0284c7", sw=3)
    s.box(575, 218, 135, 68, ["POL", "рядом с чипом"], fill="#dcfce7", stroke="#16a34a", size=15, subsize=11.5)
    s.line(710, 252, 755, 252, stroke="#16a34a", sw=4)
    s.box(760, 218, 145, 68, ["Нагрузка", "< ½ дюйма (речь/кадр)"], fill="#f0fdf4", stroke="#16a34a", size=12, subsize=10.5)
    s.box(35, 312, 870, 80, ["Пункты «Advantages» на слайде 12 (перевод + смысл):"], fill="#f8fafc", stroke="#475569", size=13)
    s.t(55, 358, "Less resistance to the powered device · Less voltage drop · Improved dynamic regulation → Fewer and smaller capacitors · Less bounce and noise", size=12, fill="#1e293b")
    D[s.sid] = s.render()

    # ---- CH 5 ----
    s = SVG("pol_four_types", 960, 430, "Четыре колонки слайда 13 Point-of-Load Comparison")
    s.title_band("JPG 13 «Point-of-Load Comparison» (стр. 48): что на кадре заполнено, а что ПУСТО", "Не додумываем пустые ячейки за автора слайда! Заполнена строка Efficiency (Low / High)")
    cols = [
        ("Linear Regulator", "Корпус с пластмассой и металлическим хвостовиком (на фото)", "Low", "#fef3c7", "#d97706"),
        ("Switching Regulator", "Небольшая микросхема на фото", "High", "#dcfce7", "#16a34a"),
        ("Power Module", "Открытая сборка с внешним дросселем", "High", "#dcfce7", "#16a34a"),
        ("Integrated Power Module", "Закрытый монолитный корпус", "High", "#dcfce7", "#16a34a"),
    ]
    for i, (name, desc, eff, ebg, est) in enumerate(cols):
        x = 30 + i * 233
        s.box(x, 90, 218, 50, name, fill="#ccfbf1", stroke="#0d9488", tc="#134e4a", size=12.5)
        s.r(x + 10, 150, 198, 75, fill="#f1f5f9", stroke="#64748b", rx=8)
        # simple icon package
        s.r(x + 70, 165, 78, 44, fill="#1e293b" if i < 2 else ("#475569" if i == 2 else "#334155"), stroke="#0f172a", rx=5)
        s.t(x + 109, 217, "фото кадра", size=10, fill="#475569", anchor="middle")
        s.r(x, 238, 218, 68, fill="#ffffff", stroke="#cbd5e1", rx=4, dash="4,3")
        s.t(x + 109, 276, "(ячейки пустые на кадре!)", size=11, fill="#94a3b8", anchor="middle")
        s.r(x, 314, 218, 50, fill=ebg, stroke=est, rx=4)
        s.t(x + 24, 345, "Efficiency:", size=12, fill="#334155", bold=True)
        s.t(x + 195, 346, eff, size=17, fill=est, bold=True, anchor="end")
        s.t(x + 109, 394, desc, size=10.5, fill="#475569", anchor="middle")
    D[s.sid] = s.render()

    # ---- CH 5 ----
    s = SVG("power_tree_jpg15", 1000, 620, "Структурная карта связей JPG 15 Power Tree")
    s.title_band("Дерево питания по JPG 15 (стр. 47) — функциональная схема наших связей кадра", "Жёлтые = DC/DC converter; Зелёные = Low dropout regulator (легенда кадра слева вверху)")
    # Legend
    s.c(35, 78, 8, fill="#facc15", stroke="#ca8a04")
    s.t(50, 83, "DC/DC converter", size=12, fill="#713f12", bold=True)
    s.c(185, 78, 8, fill="#4ade80", stroke="#15803d")
    s.t(200, 83, "Low dropout regulator", size=12, fill="#166534", bold=True)
    # Input connectors & Oring
    s.box(20, 108, 165, 48, ["PCIe Connector"], fill="#e2e8f0", stroke="#475569", size=12)
    s.box(20, 168, 165, 48, ["ATX Power Connector"], fill="#e2e8f0", stroke="#475569", size=12)
    s.box(225, 124, 120, 76, ["Oring Diode", "OR-ing входов"], fill="#f8fafc", stroke="#0f766e", size=12)
    s.line(185, 132, 220, 150, stroke="#475569", arrow=True)
    s.line(185, 192, 220, 172, stroke="#475569", arrow=True)
    s.t(132, 102, "VCC_12V_PCIE", size=10, fill="#334155")
    s.t(122, 233, "VCC_12V_ATX", size=10, fill="#334155")
    # Main bus VCC_12V thick red
    s.line(345, 162, 960, 162, stroke="#dc2626", sw=5, arrow=False)
    s.t(400, 152, "VCC_12V (главная шина 12 В после Oring Diode)", size=11.5, fill="#b91c1c", bold=True)
    # Sync block
    s.box(20, 256, 95, 46, ["240 KHz"], fill="#e2e8f0", stroke="#475569", size=12)
    s.box(132, 256, 95, 46, ["Buffer"], fill="#e2e8f0", stroke="#475569", size=12)
    s.line(115, 279, 127, 279, stroke="#475569", arrow=True)
    # Three yellow DC/DCs
    s.box(290, 230, 200, 72, ["1V @ 16A", "PTH08T0220W", "(DC/DC, плашка кадра)"], fill="#fef08a", stroke="#ca8a04", tc="#713f12", size=13, subsize=11)
    s.box(520, 230, 205, 72, ["3.3V @ 16A", "PTH08T0220W"], fill="#fef08a", stroke="#ca8a04", tc="#713f12", size=13, subsize=11)
    s.box(785, 230, 185, 72, ["5V @ 4A LT1374", "(без стрелки 240K)"], fill="#fef08a", stroke="#ca8a04", tc="#713f12", size=12.5, subsize=11)
    # 12V branch down to inputs of DC/DC
    s.path("M 390 162 L 390 225", stroke="#dc2626")
    s.path("M 622 162 L 622 225", stroke="#dc2626")
    s.path("M 875 162 L 875 225", stroke="#dc2626")
    # dashed sync arrows to first two only
    s.path("M 180 256 L 180 214 L 285 214", stroke="#1e293b", sw=1.8, dash="5,4")
    s.path("M 200 214 L 515 214", stroke="#1e293b", sw=1.8, dash="5,4")
    # Output buses VCC_INT, VCC_3V3, VCC_5V
    s.line(290, 335, 510, 335, stroke="#ea580c", sw=4, arrow=False)
    s.t(400, 356, "VCC_INT", size=12, fill="#9a3412", bold=True, anchor="middle")
    s.path("M 390 302 L 390 330", stroke="#ea580c")
    s.line(510, 335, 750, 335, stroke="#0284c7", sw=4, arrow=False)
    s.t(650, 356, "VCC_3V3", size=12, fill="#075985", bold=True, anchor="middle")
    s.path("M 622 302 L 622 330", stroke="#0284c7")
    s.line(785, 335, 980, 335, stroke="#dc2626", sw=4, arrow=False)
    s.t(882, 356, "VCC_5V", size=12, fill="#b91c1c", bold=True, anchor="middle")
    s.path("M 875 302 L 875 330", stroke="#dc2626")
    # six green TPS74401
    s.r(20, 378, 415, 205, fill="#f8fafc", stroke="#64748b", sw=1.4, rx=12)
    s.t(228, 398, "Рамка «MGT POWER SUPPLY» (3 зелёных TPS74401):", size=11.5, fill="#334155", bold=True, anchor="middle")
    mgt_lbls = ["1.2V → AVtt @ 3A", "1.2V → AVcc_PLL @ 3A", "1.0V → AVcc_MGT @ 3A"]
    for i, lbl in enumerate(mgt_lbls):
        s.box(35, 412 + i * 54, 385, 44, f"TPS74401 · {lbl}", fill="#bbf7d0", stroke="#16a34a", tc="#14532d", size=12.5)
    # Outside three TPS74401
    s.box(460, 412, 230, 48, ["TPS74401", "VCC_1V2 (1.2V) @ 3A"], fill="#bbf7d0", stroke="#16a34a", tc="#14532d", size=12, subsize=11)
    s.box(460, 476, 230, 48, ["TPS74401", "VCC_1V8 (1.8V) @ 3A"], fill="#bbf7d0", stroke="#16a34a", tc="#14532d", size=12, subsize=11)
    s.t(575, 540, "Входы этих двух — от VCC_3V3", size=11, fill="#075985", bold=True, anchor="middle")
    s.path("M 650 340 L 650 378 L 575 378 L 575 408", stroke="#0284c7")
    s.path("M 575 378 L 575 470", stroke="#0284c7")
    s.box(740, 430, 235, 60, ["TPS74401", "2.5V @ 3A → VCC_2V5"], fill="#bbf7d0", stroke="#16a34a", tc="#14532d", size=12.5, subsize=12)
    s.path("M 880 340 L 880 425", stroke="#dc2626")
    s.t(856, 540, "Питание этого LDO — от VCC_5V!", size=11, fill="#b91c1c", bold=True, anchor="middle")
    s.t(500, 604, "Токи «@ 3A» и «@ 16A» на блоках — возможности модулей (рейтинг), а потребляет нагрузка («Но сколько тока на самом деле используется» — SRT 6224.06).", size=11, fill="#1e293b")
    D[s.sid] = s.render()

    # ---- CH 6 ----
    s = SVG("buck_model_ccm", 940, 440, "Ток в дросселе идеального Buck — режим CCM (учебная модель)")
    s.title_band("Ток катушки индуктивности в Buck — модель непрерывного тока (CCM)", "Формулы инженерной модели (не надписи на кадрах): D = Vout/Vin, ΔIL = (Vin − Vout)·D/(L·fsw)")
    # Axes
    ox, oy = 90, 310
    s.line(ox, oy, 860, oy, stroke="#475569", sw=2, arrow=True)
    s.line(ox, oy, ox, 100, stroke="#475569", sw=2, arrow=True)
    s.t(875, oy + 4, "t", size=15, bold=True, fill="#475569")
    s.t(55, 105, "I_L", size=14, bold=True, fill="#475569")
    # Average line Iout
    y_avg = 220
    s.line(ox, y_avg, 850, y_avg, stroke="#16a34a", sw=2, dash="8,5", arrow=False)
    s.t(865, y_avg + 4, "Iout", size=13, bold=True, fill="#16a34a")
    # Triangle wave between y_hi=175 and y_lo=265
    y_hi, y_lo = 175, 265
    pts = []
    per = 150
    for k in range(4):
        x0 = ox + k * per
        pts.extend([(x0, y_lo), (x0 + 0.35 * per, y_hi), (x0 + per, y_lo)])
    s.poly(pts, stroke="#1d4ed8", sw=3)
    s.line(ox, y_hi, 840, y_hi, stroke="#0284c7", sw=1, dash="4,4", arrow=False)
    s.line(ox, y_lo, 840, y_lo, stroke="#0284c7", sw=1, dash="4,4", arrow=False)
    s.t(862, y_hi + 4, "IL_peak", size=11, fill="#0369a1", bold=True)
    s.t(862, y_lo + 4, "IL_min", size=11, fill="#0369a1", bold=True)
    # Ton/Toff brackets for first period
    s.path(f"M {ox} 335 L {ox + 0.35*per} 335", stroke="#ea580c", sw=2, arrow=False)
    s.t(ox + 0.18*per, 356, "Ton (ключ)", size=11, fill="#ea580c", bold=True, anchor="middle")
    s.path(f"M {ox + 0.35*per} 335 L {ox + per} 335", stroke="#9333ea", sw=2, arrow=False)
    s.t(ox + 0.68*per, 356, "Toff (ток через D)", size=11, fill="#7e22ce", bold=True, anchor="middle")
    # Vertical bracket for dIL
    s.line(58, y_hi, 58, y_lo, stroke="#dc2626", sw=2, arrow=False)
    s.t(50, y_avg + 4, "ΔIL", size=12, bold=True, fill="#dc2626", anchor="end")
    # Formula box
    s.box(510, 370, 405, 58, ["IL_peak = Iout + ΔIL/2"], fill="#eef2ff", stroke="#4338ca", size=16)
    s.box(22, 368, 455, 60, ["Пример: Vin=12, Vout=3,3, fsw=500 кГц, L=10 мкГн, Iout=2 А → ΔIL≈0,48 А, IL_peak≈2,24 А"], fill="#f8fafc", stroke="#64748b", size=12.5)
    D[s.sid] = s.render()

    # ---- CH 6 ----
    s = SVG("tps75003_block", 1000, 570, "TPS75003 по JPG 19: что внутри и какой внешний обвес")
    s.title_band("Power Supply Example — TPS75003 (JPG 19, стр. 57, «Power Supply Example»)", "Структурная перерисовка компонентов по кадру JPG 19; номера пинов корпуса на кадре НЕ указаны!")
    # Left input label
    s.box(20, 120, 135, 52, ["5 V_INPUT", "100 µF"], fill="#fee2e2", stroke="#dc2626", size=13, subsize=11)
    # Chip body
    s.r(235, 95, 260, 310, fill="#1e40af", stroke="#1e3a8a", sw=3, rx=16)
    s.t(365, 122, "TPS75003", size=17, fill="#ffffff", bold=True, anchor="middle")
    s.box(265, 136, 200, 68, ["3 A BUCK1"], fill="#10b981", stroke="#047857", tc="#ffffff", size=17)
    s.box(265, 216, 200, 68, ["3 A BUCK2"], fill="#10b981", stroke="#047857", tc="#ffffff", size=17)
    s.box(265, 296, 200, 68, ["300 mA LDO"], fill="#10b981", stroke="#047857", tc="#ffffff", size=16)
    s.t(365, 392, "имена пинов с кадра: IN1–3, EN1–3, SS1–3,", size=10.5, fill="#dbeafe", anchor="middle")
    s.t(365, 402, "DGND, IS1/IS2, SW1/2, FB1–3, OUT3, AGND", size=9.5, fill="#dbeafe", anchor="middle")
    # Input connection
    s.line(155, 145, 230, 145, stroke="#dc2626", sw=3, arrow=False)
    # SS caps under chip
    s.box(210, 422, 100, 52, ["1.5 nF", "(SS)"], fill="#f8fafc", stroke="#64748b", size=12, subsize=10)
    s.box(325, 422, 100, 52, ["1.5 nF", "(SS)"], fill="#f8fafc", stroke="#64748b", size=12, subsize=10)
    s.box(440, 422, 100, 52, ["10 nF", "(SS)"], fill="#f8fafc", stroke="#64748b", size=12, subsize=10)
    # Shunts note
    s.box(35, 235, 175, 78, ["Два шунта «0.033»", "«0.033» / «0.033»", "для контроля тока"], fill="#fef3c7", stroke="#d97706", size=12, subsize=11)
    # External buck 1 parts (right upper)
    s.box(545, 95, 145, 62, ["Ключ Q2 +", "диод D2"], fill="#fef3c7", stroke="#d97706", size=13, subsize=12)
    s.box(725, 95, 100, 62, ["15 µH", "катушка"], fill="#fde68a", stroke="#b45309", size=13, subsize=11)
    s.box(860, 95, 120, 72, ["V_CCINT", "1.2V @ 2A", "100 µF"], fill="#dcfce7", stroke="#16a34a", size=13, subsize=11.5)
    s.line(495, 170, 540, 126, stroke="#1e3a8a")
    s.line(690, 126, 720, 126, stroke="#d97706")
    s.line(825, 126, 855, 126, stroke="#16a34a")
    # External buck 2 parts (right middle)
    s.box(545, 215, 145, 62, ["Ключ Q1 +", "диод D1"], fill="#fef3c7", stroke="#d97706", size=13, subsize=12)
    s.box(725, 215, 100, 62, ["5 µH", "катушка"], fill="#fde68a", stroke="#b45309", size=13, subsize=11)
    s.box(860, 215, 120, 72, ["V_CCO", "3.3V @ 2A", "100 µF"], fill="#dcfce7", stroke="#16a34a", size=13, subsize=11.5)
    s.line(495, 250, 540, 246, stroke="#1e3a8a")
    s.line(690, 246, 720, 246, stroke="#d97706")
    s.line(825, 246, 855, 246, stroke="#16a34a")
    # LDO path bottom right
    s.box(545, 330, 260, 80, ["Делитель «61.9 k» / «15.4 k»", "конденсатор «10 µF»", "на выходе OUT3 / FB3"], fill="#f8fafc", stroke="#475569", size=12.5, subsize=11)
    s.box(835, 330, 150, 80, ["Шина на кадре:", "V_CCAUX", "3.3V @ 300 mA"], fill="#dcfce7", stroke="#16a34a", size=13, subsize=12)
    s.line(495, 340, 540, 365, stroke="#1e3a8a")
    s.line(805, 370, 830, 370, stroke="#16a34a")
    # Features box
    s.box(35, 492, 930, 64, ["Key Features дословно: Two 95%-efficient, 3-A buck controllers and one 300-mA LDO · Adjustable output voltages: From 1.2 V for Bucks, From 1.0 V for LDO · Input voltage range of 2.2 V to 6.5 V."], fill="#e0f2fe", stroke="#0284c7", size=12.5)
    D[s.sid] = s.render()

    # ---- CH 6 ----
    s = SVG("tps75003_dividers", 960, 410, "Расчёт делителей на JPG 19 — только закон Ома, без догадок о Vref")
    s.title_band("Резистивные делители JPG 19 — расчёт от известного выхода 3,3 В", "Числа резисторов с кадра: 61.9 k / 36.5 k и 61.9 k / 15.4 k · Формула делителя — модель закона Ома")
    # Divider 1 circuit
    s.t(150, 92, "У шины 3.3V @ 2A («V_CCO»)", size=13, bold=True, fill="#1d4ed8", anchor="middle")
    s.r(120, 112, 60, 28, fill="#f59e0b", stroke="#b45309", rx=4)
    s.t(150, 130, "61.9 k", size=12, bold=True, fill="#ffffff", anchor="middle")
    s.line(150, 95, 150, 110, stroke="#334155", arrow=False)
    s.line(150, 140, 150, 195, stroke="#334155", sw=2, arrow=False)
    s.c(150, 195, 5, fill="#0f172a", stroke="#0f172a")
    s.r(120, 225, 60, 28, fill="#60a5fa", stroke="#1d4ed8", rx=4)
    s.t(150, 243, "36.5 k", size=12, bold=True, fill="#ffffff", anchor="middle")
    s.line(150, 195, 150, 224, stroke="#334155", arrow=False)
    s.line(150, 253, 150, 275, stroke="#334155", arrow=False)
    s.line(128, 275, 172, 275, stroke="#334155", sw=2, arrow=False)
    s.box(40, 296, 240, 95, ["Сумма 98,4 кОм", "I = 3,3 В / 98,4 кОм ≈ 33,5 мкА", "U_ниж = 3,3·36,5/98,4 ≈ 1,224 В"], fill="#eef2ff", stroke="#4338ca", size=13, subsize=11.5)
    # Divider 2 circuit
    s.t(555, 92, "У выхода LDO «3.3V @ 300 mA» (на кадре подписан V_CCAUX)", size=12.5, bold=True, fill="#0f766e", anchor="middle")
    s.r(525, 112, 60, 28, fill="#f59e0b", stroke="#b45309", rx=4)
    s.t(555, 130, "61.9 k", size=12, bold=True, fill="#ffffff", anchor="middle")
    s.line(555, 95, 555, 110, stroke="#334155", arrow=False)
    s.line(555, 140, 555, 195, stroke="#334155", sw=2, arrow=False)
    s.c(555, 195, 5, fill="#0f172a", stroke="#0f172a")
    s.r(525, 225, 60, 28, fill="#60a5fa", stroke="#1d4ed8", rx=4)
    s.t(555, 243, "15.4 k", size=12, bold=True, fill="#ffffff", anchor="middle")
    s.line(555, 195, 555, 224, stroke="#334155", arrow=False)
    s.line(555, 253, 555, 275, stroke="#334155", arrow=False)
    s.line(533, 275, 577, 275, stroke="#334155", sw=2, arrow=False)
    s.box(420, 296, 290, 95, ["Сумма 77,3 кОм", "I = 3,3 В / 77,3 кОм ≈ 42,7 мкА", "U_ниж = 3,3·15,4/77,3 ≈ 0,657 В"], fill="#f0fdf4", stroke="#16a34a", size=13, subsize=11.5)
    s.box(730, 120, 205, 245, ["Честный принцип", "Мы не пишем паспортное Vref", "TPS75003 из неоткрытого", "PDF и не путаем шины!", "Ток в делителе — мкА,", "а силовые амперы идут", "по шине нагрузки."], fill="#fffbeb", stroke="#d97706", size=13, subsize=11.5)
    D[s.sid] = s.render()

    # ---- CH 7 ----
    s = SVG("psrr_graph", 960, 460, "Объяснение формы кривой PSRR с JPG 16")
    s.title_band("PSRR- Linear regulator — как читать график на JPG 16 (стр. 51, UG196_c10_09_100506)", "Кривая ниже — учебное сглаженное воспроизведение формы по кадру JPG 16 (подписи осей дословно)")
    # plot frame x 90..890, y 90..360
    px0, px1 = 100, 880
    py0, py1 = 100, 350
    s.r(px0, py0, px1 - px0, py1 - py0, fill="#ffffff", stroke="#64748b", sw=1.5, rx=4)
    # Y grid 0..100 dB
    for db in [0, 20, 40, 60, 80, 100]:
        yy = py1 - (db / 100.0) * (py1 - py0)
        s.line(px0, yy, px1, yy, stroke="#e2e8f0", sw=1, arrow=False)
        s.t(px0 - 12, yy + 4, str(db), size=11, fill="#475569", anchor="end")
    s.t(22, py0 + 110, "Ripple", size=11, fill="#334155", bold=True)
    s.t(22, py0 + 125, "Rejection", size=11, fill="#334155", bold=True)
    s.t(22, py0 + 140, "(dB)", size=11, fill="#334155", bold=True)
    # log X from 10 Hz (log10=1) to 1e6 (log10=6)
    def fx(f_hz):
        lv = math.log10(f_hz)
        return px0 + (lv - 1.0) / 5.0 * (px1 - px0)
    for f_hz, lbl in [(10, "10"), (100, "100"), (1000, "1k"), (10000, "10k"), (100000, "100k"), (1000000, "1M")]:
        xx = fx(f_hz)
        s.line(xx, py0, xx, py1, stroke="#e2e8f0", sw=1, arrow=False)
        s.t(xx, py1 + 22, lbl, size=12, fill="#334155", bold=True, anchor="middle")
    s.t((px0 + px1) / 2, py1 + 52, "Frequency (Hz) — логарифмическая шкала", size=13, bold=True, fill="#0f172a", anchor="middle")
    # smooth PSRR curve interpolating points: (10,72), (1000,70), (10k,52), (100k,30), (350k,10), (1e6,33)
    knots = [(10, 72), (300, 72), (1000, 70), (10000, 52), (100000, 30), (350000, 10), (1000000, 33)]
    import bisect
    xs_log = [math.log10(k[0]) for k in knots]
    pts_c = []
    for i in range(len(knots) - 1):
        f0, d0 = knots[i]
        f1, d1 = knots[i + 1]
        l0, l1 = math.log10(f0), math.log10(f1)
        for j in range(30):
            t = j / 30.0
            ll = l0 + (l1 - l0) * t
            ff = 10 ** ll
            # cosine interpolation for smoothness
            ts = (1 - math.cos(math.pi * t)) / 2
            dd = d0 + (d1 - d0) * ts
            pts_c.append((fx(ff), py1 - (dd / 100.0) * (py1 - py0)))
    pts_c.append((fx(1000000), py1 - (33 / 100.0) * (py1 - py0)))
    # shading under curve
    fill_pts = [(px0, py1)] + [(round(x, 1), round(y, 1)) for x, y in pts_c] + [(px1, py1)]
    s.add('<polygon points="' + " ".join(f"{x},{y}" for x, y in fill_pts) + '" fill="#dbeafe" opacity="0.65"/>')
    s.poly([(round(x, 1), round(y, 1)) for x, y in pts_c], stroke="#1d4ed8", sw=3.5)
    # highlight dip
    xd = fx(350000)
    s.c(xd, py1 - (10 / 100.0) * (py1 - py0), 6, fill="#ef4444", stroke="#b91c1c")
    s.t(xd, py1 - 95, "Провал ~10 дБ!", size=11.5, fill="#b91c1c", bold=True, anchor="middle")
    s.t(xd, py1 - 80, "(около 100–300+ кГц)", size=10, fill="#b91c1c", anchor="middle")
    s.t(230, 132, "≈70–73 дБ на низких частотах (лектор: «70 дБ»)", size=11.5, fill="#1d4ed8", bold=True)
    s.t(400, 408, "Чем ВЫШЕ кривая в дБ, тем СИЛЬНЕЕ подавление помехи с входа на выход (речь лектора).", size=12.5, fill="#1e3a8a", bold=True)
    D[s.sid] = s.render()

    # ---- CH 7 ----
    s = SVG("ug196_cascade", 980, 450, "Схема питания трансиверов и ядра по кадру UG196 слайда 16")
    s.title_band("Схема слева на JPG 16 «Power Supply Guidelines» (подпись UG196_c11_02_092006)", "Структурная перерисовка блоков и линий связи кадра")
    s.box(25, 180, 165, 78, ["Main Supply Bus", "основная силовая шина"], fill="#fee2e2", stroke="#dc2626", size=14, subsize=12)
    # Upper branch
    s.box(250, 85, 185, 66, ["Switching Regulator"], fill="#fef08a", stroke="#ca8a04", tc="#713f12", size=13)
    s.box(480, 85, 175, 66, ["Linear Supply Bus"], fill="#e0f2fe", stroke="#0284c7", size=13)
    s.line(190, 200, 225, 200, stroke="#dc2626", sw=2, arrow=False)
    s.line(225, 200, 225, 118, stroke="#dc2626", sw=2, arrow=False)
    s.line(225, 118, 245, 118, stroke="#dc2626", sw=2)
    s.line(435, 118, 475, 118, stroke="#0284c7")
    # three parallel linear regulators fanning out
    for i, lbl in enumerate(["Transceiver Supply 0", "Transceiver Supply 1", "Transceiver Supply N"]):
        yy = 30 + i * 64 if i < 2 else 178
    # Place them cleanly on right column with slots
    ys = [28, 100, 222]
    names = ["Linear Regulator", "Linear Regulator", "Linear Regulator"]
    outs = ["Transceiver Supply 0", "Transceiver Supply 1", "… → Transceiver Supply N"]
    for yy, nm, onm in zip(ys, names, outs):
        s.box(705, yy, 118, 46, "Linear Regulator", fill="#dcfce7", stroke="#16a34a", tc="#14532d", size=11)
        s.box(842, yy, 128, 46, onm.split(" → ")[0], fill="#f0fdf4", stroke="#16a34a", tc="#14532d", size=10.5)
        s.line(823, yy + 23, 838, yy + 23, stroke="#16a34a", arrow=True)
    s.path("M 655 110 L 680 110 L 680 51 L 700 51", stroke="#0284c7")
    s.path("M 680 110 L 680 123 L 700 123", stroke="#0284c7")
    s.path("M 680 110 L 680 245 L 700 245", stroke="#0284c7")
    s.t(570, 176, "… несколько параллельных", size=11, fill="#0369a1", anchor="middle")
    # Lower branch to FPGA Core Supply
    s.line(225, 200, 245, 335, stroke="#dc2626", sw=2)
    s.line(225, 200, 225, 335, stroke="#dc2626", sw=2, arrow=False)
    s.box(250, 305, 185, 66, ["Switching Regulator"], fill="#fef08a", stroke="#ca8a04", tc="#713f12", size=13)
    s.line(435, 338, 755, 338, stroke="#ea580c", sw=2.5)
    s.box(760, 305, 210, 66, ["FPGA Core Supply"], fill="#ffedd5", stroke="#ea580c", size=13)
    s.box(40, 392, 900, 45, ["Ключевая мысль JPG 16: питание ядра идёт напрямую от Switching Regulator (FPGA Core Supply), а чистые шины Transceiver Supply 0…N — через дополнительные Linear Regulator (LDO)!"], fill="#eff6ff", stroke="#1d4ed8", size=12)
    D[s.sid] = s.render()

    # ---- CH 7 ----
    s = SVG("ferrite_zf", 960, 460, "Как читать кривую импеданса феррита Z(f) и выбирать по двум строкам JPG 17")
    s.title_band("Импеданс феррита Z(f) зависит от частоты! (Слайд 17 «Filtering – Ferrite Beads»)", "Иллюстративные колокола импеданса по стилю графика JPG 17 — ТОЧНЫЕ паспортные значения смотри в даташите модели")
    px0, px1, py0, py1 = 90, 620, 90, 340
    s.r(px0, py0, px1 - px0, py1 - py0, fill="#ffffff", stroke="#475569", sw=1.5, rx=4)
    for z in [0, 100, 200, 300, 400, 500, 600]:
        yy = py1 - (z / 600.0) * (py1 - py0)
        s.line(px0, yy, px1, yy, stroke="#f1f5f9", sw=1, arrow=False)
        s.t(px0 - 10, yy + 4, str(z), size=10, fill="#64748b", anchor="end")
    s.t(30, py0 + 110, "Z (Ω)", size=13, bold=True, fill="#334155")
    # log freq 1 to 1000 MHz -> log10 from 0 to 3
    def fz(fm):
        return px0 + (math.log10(fm) / 3.0) * (px1 - px0)
    for fm, lbl in [(1, "1"), (10, "10"), (100, "100"), (1000, "1000")]:
        xx = fz(fm)
        s.t(xx, py1 + 20, lbl, size=11, fill="#334155", bold=True, anchor="middle")
    s.t((px0 + px1) / 2, py1 + 44, "Frequency (МГц) — лог. шкала", size=11.5, bold=True, fill="#1e293b", anchor="middle")
    curves = [
        ("BLM21PG220SN1", 80, 90, "#0ea5e9"),
        ("BLM21PG300SN1", 140, 130, "#22c55e"),
        ("BLM21PG600SN1", 260, 200, "#f59e0b"),
        ("BLM21PG221SN1", 340, 220, "#a855f7"),
        ("BLM21PG331SN1", 470, 280, "#ef4444"),
    ]
    for idx, (nm, peak_f, h_ohm, col) in enumerate(curves):
        pts_c = []
        for j in range(100):
            lf = j * 3.0 / 99.0
            f = 10 ** lf
            # bell centered at log(peak_f) with amplitude scaled
            center = math.log10(peak_f)
            amp = min(h_ohm, 160 + idx * 65)
            val = amp * math.exp(-((lf - center) / 0.45) ** 2) + 8
            val = min(595, val)
            pts_c.append((round(fz(f), 1), round(py1 - (val / 600.0) * (py1 - py0), 1)))
        s.poly(pts_c, stroke=col, sw=2.6)
        s.t(660, 108 + idx * 32, nm, size=12, fill=col, bold=True)
        s.r(642, 98 + idx * 32, 10, 10, fill=col, stroke=col, rx=2)
    s.box(640, 275, 300, 85, ["Кадр напечатал «Tens of Ω»", "В речи на 100 МГц назван пример", "600 Ом — не смешивайте без кривой!"], fill="#fffbeb", stroke="#d97706", size=11.5, subsize=10.5)
    # Bottom 2 steps boxes
    s.box(25, 408, 440, 42, "1. Determine the noise frequency — какая частота помехи?", fill="#ccfbf1", stroke="#0d9488", tc="#115e59", size=13)
    s.box(495, 408, 445, 42, "2. Determine the maximum current — какой максимальный ток?", fill="#ccfbf1", stroke="#0d9488", tc="#115e59", size=13)
    D[s.sid] = s.render()

    return D
