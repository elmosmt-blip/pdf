# -*- coding: utf-8 -*-
"""Shared helpers for chapter HTML builders with strict source/time verification."""
import html
import json
import os
import re
from helpers import (
    intuition, calcbox, srcbox, dsbox, warnbox, mathbox,
    quizblock, diagram, widget,
)
import verified_times as vt

ROOT = "/home/user/pdf"
COURSE = os.path.join(ROOT, "fpga_web_course")
HERE = os.path.dirname(os.path.abspath(__file__))


def load_slides():
    txt = open(os.path.join(COURSE, "data_slides.js"), encoding="utf-8").read()
    return json.loads(txt.split("=", 1)[1].strip().rstrip(";"))


SLIDES = load_slides()
BY_SID = {int(s["sid"]): s for s in SLIDES}
EXACT_STARTS = {round(s, 2): float(s) for s, _, _ in vt.SUBS}


def hms_floor(sec):
    t = int(sec)
    h = t // 3600
    m = (t % 3600) // 60
    ss = t % 60
    return f"{h:02d}:{m:02d}:{ss:02d}"


def tb(sec, label):
    """Time button guaranteed to have data-goto-t matching exact row[0] in TRANSCRIPT."""
    key = round(float(sec), 2)
    if key not in EXACT_STARTS:
        close = sorted(vt.SUBS, key=lambda r: abs(r[0] - key))[:4]
        raise ValueError(f"sec {sec} is not exact SRT cue start! Nearest: {[(r[0], r[2]) for r in close]}")
    exact = float(EXACT_STARTS[key])
    sstr = repr(exact)
    if sstr.endswith(".0"):
        sstr = sstr[:-2]
    clean_lbl = re.sub(r"^\d{2}:\d{2}:\d{2}\s*[—–:-]\s*", "", label).strip()
    lbl = hms_floor(exact) + (" — " + clean_lbl if clean_lbl else "")
    return (f'<button type="button" class="tc-btn" data-goto-t="{sstr}" '
            f'title="Перейти в транскрипт на строку со стартом {lbl}">'
            f'<span class="tc-ic">▶</span>{html.escape(lbl)}</button>')


def trow(items):
    return '<div class="tc-row">' + "".join(tb(s, l) for s, l in items) + "</div>"


def sb(sid, label=None):
    """Button opening slide in lightbox (no foreign analysis or slide_fig copied!)."""
    s = BY_SID[int(sid)]
    txt = label or f"Открыть кадр {int(sid)}: {s['short']} — стр. {s['page'] if s['page'] is not None else 'нет в футере'}"
    return f'<button type="button" class="btn btn-sm" data-slide-open="{int(sid)}">{html.escape(txt)}</button>'


def sb_row(sids, prefix="Связанные кадры лекции (откроются в окне крупного просмотра с проверенным разбором):"):
    btns = "".join(sb(i) for i in sids)
    return f'<div class="note srcbox"><div class="note-title">{html.escape(prefix)}</div><div class="note-body" style="display:flex;flex-wrap:wrap;gap:8px">{btns}</div></div>'


def sf(sid, caption=""):
    """Primary slide figure with immediate local <img>, data-slide-open and data-slide-slot."""
    s = BY_SID[int(sid)]
    sid_i = int(sid)
    cap = caption or s["short"]
    pg = s["page"]
    meta = s.get("pageNote", "")
    page_txt = f"стр. {pg}" if pg is not None else "без номера страницы PDF в футере"
    fig = (
        f'<figure class="slide-fig" data-slide-open="{sid_i}" '
        f'style="margin:22px 0;background:var(--card-2);border:1px solid var(--line);border-radius:16px;overflow:hidden;cursor:zoom-in">'
        f'<div class="slide-thumb" style="background:#111;line-height:0;text-align:center">'
        f'<img src="assets/slides/{html.escape(s["file"])}" alt="Слайд {sid_i} — {html.escape(s["banner"])}" '
        f'style="width:100%;height:auto;display:block"></div>'
        f'<figcaption class="sfig-cap"><span><b>Слайд {sid_i}</b> ({html.escape(page_txt)}) — {html.escape(cap)}</span>'
        f'<span class="open-hint" style="color:var(--accent);font-size:12px;font-weight:600">Крупно + разбор слайда ↗</span></figcaption>'
        f'</figure>'
    )
    return (f'<div class="slide-slot" data-slide-slot="{sid_i}" '
            f'data-caption="{html.escape(cap, quote=True)}">{fig}</div>')


def mtable(headers, rows):
    """Wrapped table that never overflows on 390px mobile."""
    th = "".join(f"<th>{html.escape(h)}</th>" for h in headers)
    body = []
    for r in rows:
        td = "".join(f"<td>{c}</td>" for c in r)
        body.append(f"<tr>{td}</tr>")
    return ('<div class="table-scroll" style="overflow-x:auto;width:100%">'
            f'<table style="width:100%;border-collapse:collapse"><thead><tr>{th}</tr></thead>'
            f'<tbody>{"".join(body)}</tbody></table></div>')


def primary_block(n, intro=""):
    """Guaranteed primary slides block for chapter n (exact SLIDES.module == n)."""
    ss = [s for s in SLIDES if s["module"] == n]
    body = "".join(sf(s["sid"], s["short"]) for s in ss)
    return (
        f'<h2 id="sec-primary-slides">Кадры лекции этой главы (привязаны к главе {n} в каталоге слайдов)</h2>'
        f'<p class="muted small">{intro or "Ниже — исходные JPG кадры лекции, чьё поле module в каталоге равно номеру этой главы. Нажмите на любой кадр, чтобы увеличить его и прочитать проверенный разбор (что реально напечатано на слайде, что сказано в речи, разбор ошибок автосубтитров и переходы по времени)."}</p>'
        + body
    )
