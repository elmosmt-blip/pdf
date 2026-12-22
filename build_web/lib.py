# -*- coding: utf-8 -*-
def tc(sec, label=None):
    sec = int(round(sec))
    h = sec // 3600; m = (sec % 3600) // 60; s = sec % 60
    txt = label or (f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}")
    hms = f"{h:02d}:{m:02d}:{s:02d}"
    return (f'<button type="button" class="tc-btn" data-goto-t="{sec}" title="Перейти к {hms} в разделе Видео и транскрипт">'
            f'<span class="tc-ic">▶</span><span>{txt}</span></button>')

def slide_fig(sid, caption="", cls=""):
    return f'<figure class="slide-fig {cls}" data-slide-open="{sid}">' \
           f'<div class="slide-thumb"><img src="assets/slides/{{FILE}}" alt="Слайд {sid}" loading="lazy"></div>' \
           f'<figcaption><b>Слайд {sid}</b> — {caption} <span class="open-hint">Нажмите для увеличения и разбора ↗</span></figcaption></figure>'

def intuition(title, body):
    return f'<div class="note intuition"><div class="note-title">💡 Интуиция: {title}</div><div class="note-body">{body}</div></div>'

def calcbox(title, body):
    return f'<div class="note calcbox"><div class="note-title">🧮 Пошаговый расчёт: {title}</div><div class="note-body">{body}</div></div>'

def srcbox(title, body):
    return f'<div class="note srcbox"><div class="note-title">🔍 Проверка источника: {title}</div><div class="note-body">{body}</div></div>'

def dsbox(title, body):
    return f'<div class="note dsbox"><div class="note-title">📟 Даташит и осциллограф: {title}</div><div class="note-body">{body}</div></div>'

def mathbox(main, note=""):
    n = f'<div class="math-note">{note}</div>' if note else ""
    return f'<div class="mathbox"><div class="math-main">{main}</div>{n}</div>'

def diagram(svg_id, caption):
    return f'<figure class="diagram-fig"><div class="diagram-canvas" data-diagram="{svg_id}"></div>' \
           f'<figcaption>{caption} <button type="button" class="mini-link" data-diagram-open="{svg_id}">Открыть крупно ↗</button></figcaption></figure>'

def widget(wid, title, desc=""):
    d = f'<p class="widget-desc">{desc}</p>' if desc else ""
    return f'<section class="widget-box" data-widget="{wid}" id="{wid}"><div class="widget-head"><span class="widget-tag">Интерактив</span><h4>{title}</h4></div>{d}<div class="widget-body" id="w-{wid}"></div></section>'

def quizblock(qids):
    import json
    return f'<section class="chapter-quiz" data-quiz-ids=\'{json.dumps(qids)}\'><h3>🎯 Проверьте себя по этой главе</h3><p class="muted">Варианты ответов каждый раз перемешиваются. После выбора сразу виден разбор.</p><div class="quiz-list"></div></section>'
