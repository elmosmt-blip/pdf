# -*- coding: utf-8 -*-
"""Builds fpga_web_course/data_slides.js (all 27 slides + verified exact SRT start times)
and rebuilds fpga_web_course/transcript.js verbatim (1754 cues) from the user SRT."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = "/home/user/pdf"
COURSE = os.path.join(ROOT, "fpga_web_course")
sys.path.insert(0, HERE)

from slides_a import SLIDES_A
from slides_b import SLIDES_B
from slides_19 import SLIDE_19
from slides_20_23 import SLIDES_20_23
from slides_24_27 import SLIDES_24_27
import verified_times as vt
from verified_times import SUBS, sref, tdict, dt

# Per-slide verified speech moments -> keys in verified_times.REF (all mapped to exact SRT s)
TIMES_KEYS = {
    1: ["subs_start", "dxf", "pwr_open"],
    2: ["dxf", "layout_limits_h", "impedance_param"],
    3: ["stk_75_2", "stk_L4_L6", "stk_curr", "stk_skin"],
    4: ["pwr_open", "pins_core_freq", "xpe", "lut_ff", "pa", "demo_measure"],
    5: ["three_volt", "vcco", "banks_def", "banks_why", "vccaux2", "virtex6_5", "mgt_clean", "vref"],
    6: ["12v_in", "12v_pol", "12v_both", "pwr_open"],
    7: ["buy_ready", "ac_dc_220_12", "ac_dc_250w", "stepdown_vs_up", "noise_vs_eff"],
    8: ["ldo_simple", "ldo_fb", "ldo_drop", "ldo_heat_trans", "ldo_when_not"],
    9: ["eff_def", "eff_formula", "eff_ldo", "eff_08"],
    10: ["buck_hi_eff", "buck_core_io", "buck_vs_boost", "buck_ext_l", "buck_duty50"],
    11: ["rect_bridge", "rect_ac_dc", "buck_lc_filter", "buck_l_curr", "buck_c_hold"],
    12: ["pol_std", "pol_mod", "pol_tht", "pol_caps", "pol_pcie", "pol_ind_tr"],
    13: ["pol_cmp1", "pol_quiet", "pol_ldo_ans", "pol_ldo_price", "pol_ldo_size", "pol_ldo_min", "pol_dyn"],
    14: ["12v_in", "12v_pol", "12v_both", "pol_std"],
    15: ["power_tree", "oring", "tr_12_33", "tree_16a", "tree_3a", "tree_real_i", "sw_f_240"],
    16: ["psrr_open", "psrr_name", "psrr_more_db", "psrr_70", "psrr_300k", "psrr_pass", "psrr_caps", "psrr_adc"],
    17: ["bead_f", "bead_dc", "b0402", "b0805", "dcr_low", "murata_ref", "bead_r_hf", "bead_sens"],
    18: ["ti_linear", "eval_board", "mod_12v_5", "mod_vout", "mod_12a"],
    19: ["tps_intro", "tps_q", "tps_l", "tps_d", "tps_ldo300", "tps_heat", "tps_place", "shunt_def", "pwm_duty_power"],
    20: ["ps_need", "ps_en", "ps_lt", "ps_12", "ps_cpld", "ps_reset"],
    21: ["task_chip", "task_datasheet", "bom_1", "por_use", "por_when", "max_pin", "mic_ep", "mic_od_def", "mic_od_pull"],
    22: ["task_chip", "task_three", "task_5v", "task_vout", "task_seq", "task_no_ic", "task_10min", "bom_1"],
    23: ["osc_key", "osc_xtal", "osc_lvds", "osc_pll", "clk_srcsync", "clk_sys"],
    24: ["clk_sys", "clk_setup_hold", "clk_dout", "clk_tco", "clk_srcsync"],
    25: ["clk_10ns", "clk_ts", "clk_th", "clk_jit", "clk_win65", "clk_pm325", "clk_15cm", "clk_30cm", "clk_no_calc"],
    26: ["clk_prob", "clk_noise_free", "clk_first", "clk_short", "clk_min_via", "clk_term", "clk_short2"],
    27: ["via_dep", "via_heat", "via_3a_45", "via_19a", "via_62", "via_aspect", "cond_1000_50", "cond_12", "hw_play", "hw_free", "hw_in_force", "hw_nosub"],
}

# Verbatim onScreen strings read directly from full JPG 21 (checked visually on original image and 2x crop)
ONSCREEN_21_EXACT = [
    "Баннер на красной полосе: «Task – Power Sequence». Футер слева: «BD – FPGA Power Supply - 65», по центру внизу «© Copyright 2011 Xilinx», справа логотип «XILINX». В правом верхнем углу окно веб-камеры «Moshe Dvilansky».",
    "В правой части слайда — белый прямоугольник символа микросхемы с чёрной рамкой. Сверху внутри рамки надпись «MIC68200-1.5YML», по центру «U1» и под ним жирным шрифтом «Master».",
    "Надписи выводов внутри рамки: слева сверху вниз столбиком «IN», «EN», «RC» (напротив каждой из этих трёх слева от рамки есть короткий внешний вывод-штрих); справа вверху «OUT» (напротив неё справа нарисован внешний вывод-штрих). В нижнем ряду внутри рамки слева направо стоят три надписи «DELAY», «GND» и «POR». Внешние штрихи в нижней части: один короткий вывод-штрих идёт вниз из нижней грани рамки под словом «GND», а один боковой штрих выходит вправо из правой грани рамки на уровне нижнего ряда (напротив зоны «POR»). На левой грани рамки на уровне надписи «DELAY» отдельного внешнего штриха НЕТ. На кадре напечатано полное слово «DELAY» (в титрах/справочных текстах иногда встречается сокращение DLY — это не надпись кадра).",
    "Внизу слева заголовок «Ordering Information» и таблица с шестью колонками, точные заголовки шапки: «Part Number», «Marking Code», «Output Current», «Voltage*» (со звёздочкой!), «Junction Temp. Range», «Package**» (с двумя звёздочками).",
    "Строка 1 таблицы: «MIC68200-1.2YML» | «ZC12» | «2.0A» | «1.2V» | «–40°C to +125°C» | «PB-Free 10-Pin 3x3 MLF®».",
    "Строка 2 таблицы: «MIC68200-1.5YML» | «ZC15» | «2.0A» | «1.5V» | «–40°C to +125°C» | «PB-Free 10-Pin 3x3 MLF®».",
    "Строка 3 таблицы: «MIC68200-1.8YML» | «ZC18» | «2.0A» | «1.8V» | «–40°C to +125°C» | «PB-Free 10-Pin 3x3 MLF®».",
    "Строка 4 таблицы: «MIC68200-2.5YML» | «ZC25» | «2.0A» | «2.5V» | «–40°C to +125°C» | «PB-Free 10-Pin 3x3 MLF®».",
    "Строка 5 таблицы: «MIC68200-3.3YML» | «ZC33» | «2.0A» | «3.3V» | «–40°C to +125°C» | «PB-Free 10-Pin 3x3 MLF®».",
    "Строка 6 таблицы (регулируемая версия ADJ): «MIC68200YML» (без суффикса с цифрами напряжения!) | «ZAAA» | «2.0A» | «ADJ» | «–40°C to +125°C» | «PB-Free 10-Pin 3x3 MLF®».",
    "Под таблицей сноски «Notes:» — две строки дословно: «* For additional voltage options, contact Micrel Marketing.» («по дополнительным вариантам напряжения обращайтесь в маркетинг Micrel») и «** MLF® is a GREEN RoHS compliant package. Lead finish is NiPdAu. Mold compound is Halogen Free.» («корпус MLF® экологичный по RoHS GREEN, финиш выводов NiPdAu, литой компаунд без галогенов»).",
]

SRCNOTE_21_EXTRA = f"""
<div class="callout" style="border-left:4px solid #0ea5e9;background:#f0f9ff;padding:10px 12px;margin-bottom:10px">
<p><b>Разграничение трёх источников на странице 65 (проверено глазами на оригинальном JPG 1600×900 и макро-кропе символа):</b></p>
<ol>
<li><b>Напечатано на самом JPG 21 (блок «На экране» выше — дословно):</b> название модели на символе <code>MIC68200-1.5YML</code>, имена пинов <code>IN, EN, RC, DELAY, OUT, GND, POR</code>; таблица заказа с пятью фиксированными напряжениями (<code>1.2V, 1.5V, 1.8V, 2.5V, 3.3V</code> — все нужные нам для задания 3,3 / 2,5 / 1,8 В <b>есть</b> в таблице!) и шестой строкой <code>MIC68200YML</code> с кодом маркировки <code>ZAAA</code> и значением <code>ADJ</code> в колонке <code>Voltage*</code>; во всех шести строках <code>Output Current</code> = <b>«2.0A»</b>, <code>Junction Temp. Range</code> = <b>«–40°C to +125°C»</b>, <code>Package**</code> = <b>«PB-Free 10-Pin 3x3 MLF®»</b>; сноски Micrel Marketing и про NiPdAu / Halogen Free.</li>
<li><b>Чего НЕТ в тексте кадра (берётся из полного PDF-даташита Micrel/Microchip MIC68200 — используется в детальном разборе справа/ниже с явной пометкой «по даташиту»):</b> слово «Peak» рядом с 2.0 А и разница «1 A Continuous vs 2 A Peak Start Up», значение опорного напряжения <code>Vref = 0,5 В</code> у ADJ, рабочий диапазон входа <code>1,65–5,5 В</code>, расшифровка <code>RC</code> = Ramp Control и ток пина RC ~1 мкА, коэффициент задержки DLY <code>1,1 мс/нФ</code>, погрешность порога POR (~7,5–12,5 %), пороги логики EN (~1,0 В / 0,2 В) и абсолютный максимум <code>V_IN + 0,3 В</code> (в речи встречается дословно «максимальный рейтинг — это Vcc плюс 0,3 вольта»!). Поэтому мы никогда не пишем в «На экране» эти цифры как надписи слайда — это параметры из спецификации чипа.</li>
<li><b>Что подтверждает сама речь лектора при разборе задания (нажмите кнопку, чтобы услышать/увидеть строку субтитров):</b>
<p style="margin-top:6px">
{dt('task_chip', '02:15:25 — задача про MIC68200')}
{dt('task_datasheet', '02:16:28 — смотреть пины даташита')}
{dt('task_datasheet', 'дословно про выводы (8188.10 с)')}
</p>
</li>
</ol>
</div>
"""


def build_verified_srcnote_21(old_srcnote):
    # Clean old srcnote bullet about '2.0A' so it explicitly cites the external datasheet PDF and not the JPG text
    fixed_old = old_srcnote.replace(
        "<li><b>Опечатка/частное уточнение цифры «2.0A»:</b> студент, увидевший в таблице 2.0A в шестой строке, может решить, что «фиксированные модели 1,2–3,3 В держат ровно 2 А, а ADJ тоже 2 А». Неправильно: «2.0A» здесь — пиковый стартовый импульс, длительный допустимый ток у всего семейства — <b>1 А</b>. Подчёркиваем: на самом кадре стр. 65 напечатано именно «2.0A» (в таблице порядка изделий даташита Micrel так записан номинал серии), но буллеты паспорта характеристик уточняют разницу Peak vs Continuous.</li>",
        "<li><b>Про цифру «2.0A» в таблице стр. 65 — честное объяснение источника:</b> на самом JPG 21 в колонке «Output Current» во всех шести строках напечатано просто <b>«2.0A»</b> — слова «Peak» на кадре рядом с 2.0A нет! Пояснение «2.0 А — пиковый ток на старте (Peak Start Up), а длительный непрерывный рабочий ток — 1 А (Continuous Operating Current)» берётся из списка <b>Features / Electrical Characteristics полного даташита MIC68200</b> (Micrel/Microchip), а не из таблицы заказа на кадре. При этом для инженера главное не зависеть ни от той ни от другой цифры вслепую, а считать тепло: P = (V<sub>in</sub> − V<sub>out</sub>)·I — например при 5 В на входе и 1,8 В на выходе ток 1 А даёт 3,2 Вт внутри крошечного корпуса «3x3 MLF®», размер которого напечатан прямо в колонке Package**!</li>"
    )
    # Fix minor phrase in old srcnote about '7 contacts': accurate on-screen symbol labels are 7 names IN EN RC DELAY OUT GND POR
    fixed_old = fixed_old.replace(
        "Также название «DELAY» на символе соответствует тому, что в даташите часто называют сокращённо «DLY».",
        "Также название «DELAY» напечатано на символе полностью, а в таблице пинов полного даташита этот же вывод обозначен «DLY» (тот же смысл — задержка)."
    )
    extra_speech = f"""
<div class="callout" style="background:#eff6ff;border-left:4px solid #2563eb;padding:10px 12px;margin:10px 0">
<p style="margin:0 0 6px 0"><b>Подтверждение механизма последовательности речью (нажмите — перейдёт к точной строке субтитров, точное время старта строки из SRT):</b></p>
<p style="margin:4px 0">
{dt('task_chip', '02:15:25 — «Это ваш чип MIC…»')}
{dt('task_vout', '02:15:38 — «3,3, 2,5 и 1,8 вольта»')}
{dt('task_seq', '02:15:45 — «Power Sequence»')}
{dt('task_no_ic', '02:15:48 — «Без внешнего компонента»')}
{dt('task_datasheet', '02:16:28 — смотреть пины даташита')}
</p>
<p style="margin:4px 0">
{dt('bom_1', '02:22:59 — как можно меньше позиций в BOM')}
{dt('por_use', '02:25:53 — Enable лучше к Power and Reset')}
{dt('por_when', '02:26:12 — POR появляется, когда напряжение стабилизируется')}
</p>
<p style="margin:4px 0">
{dt('max_pin', '02:26:55 — «максимальный рейтинг Vcc + 0,3 В»')}
{dt('mic_ep', '02:28:13 — E-pad подключить к земле GND + про Open Drain')}
{dt('mic_od_def', '02:28:33 — Open Drain нужен pull-up резистор!')}
</p>
<p style="font-size:13px;color:#334155;margin-top:6px">Заметьте по таймкодам: секунда <code>{sref('mic_ep'):.2f}</code> = <b>02:28:13</b> (7200 + 1693,02), а не «28:13 минуты после полудня» — это стандартный формат <i>часы:минуты:секунды</i>. Плюс лектор отдельно устно сказал про <b>тепловой пэд (E-pad) → обязательно GND</b> — самой аббревиатуры «EP/EPAD» на картинке символа стр. 65 нет, там стоит надпись <code>GND</code>.</p>
</div>
"""
    return extra_speech + fixed_old


def enhance_s19():
    a = SLIDE_19["analysis"]
    old = "смотрите кнопку таймкода):"
    # Replace bare srefs mentions in text with real verified buttons in extra block at end of analysis
    buttons = (
        '<h3>Быстрый переход к живой речи по этому слайду (секунды — точные старты строк из .srt)</h3>'
        '<p>' + " ".join(dt(k, lbl) for k, lbl in [
            ("tps_intro", "02:09:48 — чип TPS75003"),
            ("tps_q", "02:10:13 — внешний транзистор"),
            ("tps_l", "02:10:16 — и катушки"),
            ("tps_d", "02:10:19 — есть диод"),
            ("tps_ldo300", "02:10:21 — маленький, 300 мА"),
            ("tps_heat", "02:10:26 — нагрев трёх компонентов в одном чипе!"),
            ("tps_place", "02:10:36 — как размещаем этот компонент"),
            ("shunt_def", "02:11:03 — падение напряжения на шунте"),
            ("ps_need", "02:12:02 — старт блока Power Sequence"),
        ]) + '</p>'
    )
    SLIDE_19["analysis"] = a + buttons
    # Fix mention 'на 02:10:58–02:11:03' consistency in Q36 label inside quiz_part2 (already close enough: 7863.42=2:11:03)


def main():
    enhance_s19()

    # 1. Rebuild transcript.js strictly from user SRT (all 1754 cues, verbatim text, exact s/e)
    srt_path = os.path.join(COURSE, "assets", "subs", "lecture_12.20_ru.srt")
    orig_path = os.path.join(ROOT, "google_drive", "lecture_12.20_титры_ru.srt")
    assert SUBS == [(r[0], r[1], r[2]) for r in vt._parse()]
    if os.path.exists(orig_path):
        assert SUBS == vt._parse()

    meta = {
        "firstSec": SUBS[0][0], "lastSec": SUBS[-1][1],
        "rawCount": len(SUBS), "lineCount": len(SUBS), "mergedCount": len(SUBS),
        "videoDurationSec": 10555,
        "startLabel": "00:29:00", "endLabel": "02:55:55",
        "note": "Все 1754 блока исходного файла субтитров (ASR+машперевод) дословно, без склеек. Покрытие 00:29:00–02:55:55; первых ~29 минут русских субтитров в исходнике нет."
    }
    tr_lines = [
        "window.TRANSCRIPT_META = " + json.dumps(meta, ensure_ascii=False) + ";",
        "window.TRANSCRIPT = ["
    ]
    for s, e, t in SUBS:
        tr_lines.append(json.dumps([s, e, t], ensure_ascii=False) + ",")
    tr_lines[-1] = tr_lines[-1].rstrip(",")
    tr_lines.append("];")
    with open(os.path.join(COURSE, "transcript.js"), "w", encoding="utf-8") as f:
        f.write("\n".join(tr_lines) + "\n")

    # 2. Build data_slides.js (27 slides, src, exact times)
    all_s = SLIDES_A + SLIDES_B + [SLIDE_19] + SLIDES_20_23 + SLIDES_24_27
    all_s.sort(key=lambda d: d["sid"])
    assert [d["sid"] for d in all_s] == list(range(1, 28))
    assert len(set(d["file"] for d in all_s)) == 27

    srt_exact_set = set(round(x[0], 2) for x in SUBS)

    out = []
    for d in all_s:
        sid = d["sid"]
        p = os.path.join(COURSE, "assets", "slides", d["file"])
        assert os.path.isfile(p) and os.path.getsize(p) > 10000, f"Missing JPG {p}"
        times = []
        seen = set()
        for k in TIMES_KEYS[sid]:
            t = tdict(k)
            if t["s"] not in seen:
                seen.add(t["s"])
                assert round(t["s"], 2) in srt_exact_set, (sid, k, t)
                times.append(t)
        on_screen = ONSCREEN_21_EXACT if sid == 21 else d["onScreen"]
        srcnote = build_verified_srcnote_21(d["srcnote"]) if sid == 21 else d["srcnote"]
        # Verify all data-goto-t in analysis/srcnote have exact SRT start
        import re
        for html_piece in (d["analysis"], srcnote):
            for gt in re.findall(r'data-goto-t="([0-9.]+)"', html_piece):
                assert round(float(gt), 2) in srt_exact_set, f"Unverified data-goto-t={gt} in slide {sid}"
        obj = {
            "sid": sid,
            "file": d["file"],
            "src": "assets/slides/" + d["file"],
            "module": d["module"],
            "banner": d["banner"],
            "page": d["page"],
            "pageNote": d.get("pageNote", ""),
            "short": d["short"],
            "onScreen": on_screen,
            "analysis": d["analysis"],
            "srcnote": srcnote,
            "times": times,
        }
        out.append(obj)

    js = "window.SLIDES = [\n" + ",\n".join(json.dumps(o, ensure_ascii=False) for o in out) + "\n];\n"
    with open(os.path.join(COURSE, "data_slides.js"), "w", encoding="utf-8") as f:
        f.write(js)
    print(f"OK: transcript.js ({len(SUBS)} cues), data_slides.js ({len(out)} slides, {len(js)} chars).")


if __name__ == "__main__":
    main()
