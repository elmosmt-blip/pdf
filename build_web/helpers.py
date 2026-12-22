# -*- coding: utf-8 -*-
"""Common helpers used by chapter builders to emit clean self-contained HTML blocks."""
import html
import json

def hhmmss(sec):
    s = int(round(sec))
    h = s // 3600
    m = (s % 3600) // 60
    ss = s % 60
    return f"{h:02d}:{m:02d}:{ss:02d}" if h > 0 else f"{m:02d}:{ss:02d}"

def tc(sec, label):
    lbl = hhmmss(sec) + (" — " + html.escape(label) if label else "")
    return (f'<button type="button" class="tc-btn" data-goto-t="{int(sec)}" '
            f'title="Перемотать видео / перейти в транскрипт на {hhmmss(sec)}">'
            f'<span class="tc-ic">▶</span>{lbl}</button>')

def tc_row(items):
    return '<div class="tc-row">' + "".join(tc(s, l) for s, l in items) + "</div>"

def intuition(title, body):
    return (f'<div class="note intuition"><div class="note-title">💡 Интуиция: {title}</div>'
            f'<div class="note-body">{body}</div></div>')

def calcbox(title, body):
    return (f'<div class="note calcbox"><div class="note-title">🧮 Расчёт с числами: {title}</div>'
            f'<div class="note-body">{body}</div></div>')

def srcbox(title, body):
    return (f'<div class="note srcbox"><div class="note-title">🔍 Проверка источника: {title}</div>'
            f'<div class="note-body">{body}</div></div>')

def dsbox(title, body):
    return (f'<div class="note dsbox"><div class="note-title">📄 Что проверить в даташите и на осциллографе: {title}</div>'
            f'<div class="note-body">{body}</div></div>')

def warnbox(title, body):
    return (f'<div class="note warnbox"><div class="note-title">⚠️ Типовая ошибка: {title}</div>'
            f'<div class="note-body">{body}</div></div>')

def mathbox(formula, note=""):
    n = f'<div class="math-note">{note}</div>' if note else ""
    return f'<div class="mathbox"><div class="math-main">{formula}</div>{n}</div>'

def slide_fig(sid, caption=None, cls=""):
    cap = caption or ""
    return (f'<div class="slide-slot" data-slide-slot="{int(sid)}" '
            f'data-caption="{html.escape(cap, quote=True)}" data-cls="{html.escape(cls, quote=True)}"></div>')

def diagram(svg_id, caption):
    return (f'<figure class="diagram-fig"><div class="diagram-canvas" data-diagram="{html.escape(svg_id)}"></div>'
            f'<figcaption><span>{caption}</span>'
            f'<button type="button" class="mini-link" data-diagram-zoom="{html.escape(svg_id)}">Увеличить схему ⤢</button></figcaption></figure>')

def widget(wid, title, desc):
    return (f'<section class="widget-box" id="w-{wid}"><div class="widget-head">'
            f'<span class="widget-tag">Виджет {wid}</span><h4>{title}</h4></div>'
            f'<p class="widget-desc">{desc}</p><div class="w-mount" data-widget="{wid}"></div></section>')

def quizblock(qids):
    arr = ",".join(str(int(q)) for q in qids)
    return (f'<div class="chapter-quiz" data-quiz-ids="[{arr}]" data-quiz-id="{int(qids[0]) if qids else 0}">'
            f'<h2 id="ch-quiz">Проверь себя — квиз главы</h2>'
            f'<p class="muted small">Ответы перемешиваются при каждом показе. Нажимайте на вариант, чтобы сразу увидеть верный ответ и подробное объяснение. '
            f'<button type="button" class="btn btn-sm quiz-retry">Перемешать и пройти заново</button></p>'
            f'<div class="quiz-list"></div></div>')
