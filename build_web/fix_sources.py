# -*- coding: utf-8 -*-
"""Clean source attributions in quiz_part2.py and add extra verified time keys."""
import os

HERE = os.path.dirname(os.path.abspath(__file__))

def fix_quiz_part2():
    p = os.path.join(HERE, "quiz_part2.py")
    s = open(p, encoding="utf-8").read()

    # Q55: remove exact clock/date in option text (per explicit task rule) and refine Q options.
    old_q55 = "На экране Windows 11 (9:00:55 PM, 12/20/2026) открыто окно программы"
    if old_q55 in s:
        s = s.replace(old_q55, "Это скриншот рабочего стола Windows (а не страница PDF и не «презентация Clock»): на весь экран открыто окно программы")

    # Make attributions explicit in Q41, Q42, Q45 exp and Q39/Q64 mention datasheet origin.
    s = s.replace(
        "Если пин RC оставить открытым (без конденсатора), регулятор стартует очень быстро (десятки микросекунд) — для задачи с одновременным питанием нескольких ступеней лектор как раз скептически отнёсся к слепой ставке на одни только ёмкости задержек без контроля стабильности предыдущей шины (мы видели его уточнение в речи около 02:23:50–02:24:04).",
        "Важно различать источники: на самом JPG 21 (стр. 65) напечатаны только сами обозначения пинов на символе «RC» и «DELAY» (в тексте даташита — DLY); расшифровка RC как Ramp Control и коэффициенты (ток заряда ~1 мкА на RC, 1,1 мс/нФ на задержку готовности DLY) взяты из полного PDF-даташита Micrel/Microchip MIC68200, а НЕ напечатаны в этой таблице заказа на слайде! А у лектора мы проверили дословный смысл речи на 02:23:50–02:23:57 (точные строки SRT с секундами 8630.36, 8633.44, 8636.46): студент предлагает «Кстати, можно выполнить всю последовательность с помощью задержки… Здесь есть вывод задержки, на который ставят конденсатор. В зависимости от ёмкости конденсатора определяется момент срабатывания» — но лектор тут же возражает «Но ведь ты же не просто так на это опираешься, верно?», и в итоговом обсуждении на 02:25:53 (`8753.10` в SRT) подтверждается более надёжная привязка EN к POR («Power and Reset»), ведь момент срабатывания по плавной ёмкости зависит от допусков C и условий старта, а POR по речи (`8772.94`) «появляется в тот момент, когда напряжение стабилизируется»."
    )
    s = s.replace(
        "Во всех шести строках колонка «Output Current» напечатана одинаково — «2.0A».",
        "Во всех шести строках колонка «Output Current» напечатана одинаково — «2.0A»."
    )
    # Make Q41 and Q42 state where Vref=0.5V and 1A continuous come from right inside question (honest)
    s = s.replace(
        "если внутренняя опора этой модели равна 0,5 В?",
        "если опорное напряжение на входе обратной связи у регулируемой ADJ-версии по полному даташиту равно Vref = 0,5 В? (Уточнение источника: на самом JPG 21 в колонке Voltage* напечатано просто «ADJ», а значение опоры 0,5 В берётся из раздела Electrical Characteristics полного даташита MIC68200.)"
    )
    s = s.replace(
        "Нет! В паспорте уточняется, что 2.0 А — это пиковый ток ТОЛЬКО на этапе старта (Peak Start Up), а максимальный непрерывный длительный рабочий ток — 1 А (Continuous Operating Current)!",
        "Нет! В паспорте (в Features даташита MIC68200 — не в колонке таблицы заказа на кадре JPG 21, где напечатано только «2.0A») уточняется, что 2.0 А — это пиковый ток только на этапе старта («Peak Start Up»), а максимальный непрерывный длительный рабочий ток — 1 А («Continuous Operating Current»)! "
    )
    s = s.replace(
        "В паспорте уточняется, что 2.0 А — это пиковый ток ТОЛЬКО на этапе старта (Peak Start Up), а максимальный непрерывный длительный рабочий ток — 1 А (Continuous Operating Current)! Плюс учитывайте тепло",
        "В паспорте (в Features даташита MIC68200 — не в колонке таблицы заказа на кадре JPG 21, где напечатано только «2.0A») уточняется, что 2.0 А — это пиковый ток только на этапе старта («Peak Start Up»), а максимальный непрерывный длительный рабочий ток — 1 А («Continuous Operating Current»)! Плюс учитывайте тепло"
    )
    # Q39: clarify origin of ~10% threshold
    s = s.replace(
        "(подтверждает, что выход в пределах допуска ~10 % и прошла задержка DLY)",
        "(подтверждает по порогу компаратора даташита, что выход поднялся в окно вблизи номинала — по даташиту порядка ±10 % — и прошла задержка вывода DLY/DELAY; число 10 % взято из полного PDF даташита, а не из надписей на JPG 21)"
    )
    # Q64 options cleanup
    s = s.replace(
        "(уже при пересечении напряжением порога EN ~1,0 В, когда на выходе OUT1 ещё даже нет трети от 3,3 В!). А выход POR устроен логически: пока выход U1 ниже порога готовности (в пределах около 10 % от номинала)",
        "(пока напряжение только нарастает и ещё далеко от номинала 3,3 В!). А выход POR устроен логически (по полному даташиту с компаратором): пока выход U1 ниже порога готовности"
    )
    # Clean markdown backticks in questions so rendered cards don't show raw backtick text oddly
    s = s.replace("`27_versaclock_demo.jpg`", "27_versaclock_demo.jpg")
    s = s.replace("В файле русских субтитров .srt", "В файле русских субтитров .srt")

    # Remove trailing self-slice line if present for clean readable source
    lines = s.splitlines()
    clean_lines = []
    for ln in lines:
        if ln.strip().startswith("QUIZ_2 = QUIZ_2[:") and ("filter" not in ln):
            continue
        clean_lines.append(ln)
    s = "\n".join(clean_lines) + "\n"
    open(p, "w", encoding="utf-8").write(s)

    import importlib.util
    spec = importlib.util.spec_from_file_location("qp2_new", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert len(mod.QUIZ_2) == 32
    assert sorted(q["id"] for q in mod.QUIZ_2) == list(range(33, 65))
    q55 = [q for q in mod.QUIZ_2 if q["id"] == 55][0]
    for o in q55["opts"]:
        assert "9:00" not in o and "2026" not in o, q55
    print("quiz_part2.py cleaned and verified: 32 unique questions Q33..Q64.")


def add_extra_ref_keys():
    p = os.path.join(HERE, "verified_times.py")
    s = open(p, encoding="utf-8").read()
    extra = '''
REF.update({
    "mod_vout": (7727.44, "0,6 до 5 вольт", "Речь про выходной диапазон модулей с экрана LTM46xx: «от 0,6 до 5 вольт»"),
    "cpld_27": (10477.80, "не связаны с лицензией", "Лектор поясняет: домашки остаются в силе, «они связаны с этим», а не с лицензией"),
    "ltm_50_12": (7741.76, "60 ампер", "Упоминание больших модулей (речь на фоне слайда 18 упоминает показатель мощных DC-DC модулей — сверяйте конкретную модель по написанному на слайде: у PTH08T2xxW «Up to 50 A», у LTM46xx «Up to 12 A»)"),
    "nab_e_8644": (8644.80, "3,3 вольта", "Студенты на рисовании: «на вход поступает 5 вольт, а на выходе — 3,3 вольта» (в титрах ASR «N-A-B-E» = Enable, а «V-E» = Vcc/Enable обозначения)"),
    "task_cadence": (8472.80, "конденсатору", "Обсуждение в зале про заряд конденсатора и последовательное соединение"),
})
'''
    if '"mod_vout":' not in s:
        # insert REF.update before _CACHE = {}
        marker = "_CACHE = {}"
        s = s.replace(marker, extra + "\n" + marker)
        open(p, "w", encoding="utf-8").write(s)
    print("verified_times.py extra keys added.")

if __name__ == "__main__":
    fix_quiz_part2()
    add_extra_ref_keys()
