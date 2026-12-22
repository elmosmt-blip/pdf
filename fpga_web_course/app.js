/* FPGA Power Supply Web Course — offline SPA controller (vanilla JS, no network calls at startup). */
(function () {
  "use strict";
  if (window.__FPGA_APP_INITED__) return;
  window.__FPGA_APP_INITED__ = true;

  var SLIDES = window.SLIDES || [];
  var SLIDE_BY_SID = {};
  SLIDES.forEach(function (s) { SLIDE_BY_SID[Number(s.sid)] = s; });

  var TRANSCRIPT = window.TRANSCRIPT || [];
  var T_META = window.TRANSCRIPT_META || {};
  var TRANSCRIPT_STARTS = TRANSCRIPT.map(function (r) { return Number(r[0]); });

  var QUIZ_DATA = window.QUIZ_DATA || window.QUIZ || [];
  var QUIZ_BY_ID = {};
  QUIZ_DATA.forEach(function (q) { QUIZ_BY_ID[Number(q.id)] = q; });

  var GLOSSARY = window.GLOSSARY || [];
  var GLOSS_CATS = window.GLOSS_CATS || [];
  var DIAGRAMS = window.DIAGRAMS || {};
  var CHAPTERS = window.CHAPTERS || [];
  var TIMELINE = window.TIMELINE || [];
  var CMETA = window.COURSE_META || {};

  function $(sel, root) { return (root || document).querySelector(sel); }
  function $$(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }
  function escHtml(str) {
    return String(str == null ? "" : str)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
  }
  var svgMountCounter = 1;
  function uniquifySvgIds(svgStr, prefix) {
    var ids = [];
    var m;
    var reId = /\bid="([^"]+)"/g;
    while ((m = reId.exec(svgStr)) !== null) {
      if (ids.indexOf(m[1]) < 0) ids.push(m[1]);
    }
    var map = {};
    ids.forEach(function (old) { map[old] = prefix + "_" + old; });
    var out = svgStr.replace(/\bid="([^"]+)"/g, function (_, old) { return 'id="' + map[old] + '"'; });
    Object.keys(map).forEach(function (old) {
      var escOld = old.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
      out = out.replace(new RegExp("url\\(#\\s*" + escOld + "\\s*\\)", "g"), "url(#" + map[old] + ")");
      out = out.split('href="#' + old + '"').join('href="#' + map[old] + '"');
    });
    return out;
  }

  function hmsFloor(sec) {
    var t = Math.max(0, Math.floor(Number(sec) || 0));
    var h = Math.floor(t / 3600);
    var m = Math.floor((t % 3600) / 60);
    var s = t % 60;
    function p2(n) { return (n < 10 ? "0" : "") + n; }
    return p2(h) + ":" + p2(m) + ":" + p2(s);
  }
  function tAttrNum(sec) {
    // Same canonical string style as ch_common.tb(): integer string for whole seconds
    var f = parseFloat(Number(sec).toFixed(2));
    return Number.isInteger(f) ? String(f) : String(f);
  }

  // Safe storage (works on file:// even if localStorage throws SecurityError)
  var memStore = {};
  function lsGet(k, fallback) {
    try {
      var v = window.localStorage.getItem(k);
      return v !== null ? v : (memStore[k] !== undefined ? memStore[k] : fallback);
    } catch (e) {
      return memStore[k] !== undefined ? memStore[k] : fallback;
    }
  }
  function lsSet(k, val) {
    memStore[k] = String(val);
    try { window.localStorage.setItem(k, String(val)); } catch (e) { /* ignore */ }
  }

  // Find exact cue start from TRANSCRIPT for any input time in seconds
  function nearestRow(sec) {
    if (!TRANSCRIPT.length) return null;
    var t = Number(sec);
    if (!isFinite(t)) t = TRANSCRIPT[0][0];
    var lo = 0, hi = TRANSCRIPT_STARTS.length - 1;
    while (lo < hi) {
      var mid = (lo + hi) >> 1;
      if (TRANSCRIPT_STARTS[mid] < t) lo = mid + 1; else hi = mid;
    }
    var bestIdx = lo;
    if (lo > 0 && Math.abs(TRANSCRIPT[lo - 1][0] - t) <= Math.abs(TRANSCRIPT[lo][0] - t)) bestIdx = lo - 1;
    return { idx: bestIdx, row: TRANSCRIPT[bestIdx] };
  }

  function makeTbtn(sec, label) {
    var info = nearestRow(sec);
    var exact = info ? Number(info.row[0]) : Number(sec);
    var lbl = hmsFloor(exact) + (label ? (" — " + label) : "");
    return '<button type="button" class="tc-btn" data-goto-t="' + tAttrNum(exact) + '" title="Перейти в транскрипт на точную строку со стартом ' + tAttrNum(exact) + ' с">' +
      '<span class="tc-ic">▶</span>' + escHtml(lbl) + "</button>";
  }

  // Global app state
  var state = {
    view: "home",        // home | ch | slides | quizzes | glossary | practice | video
    ch: 1,
    readMap: {},
    theme: lsGet("fpga_theme", "light"),
    studyT: Number(CMETA.transcriptFirst || (TRANSCRIPT[0] ? TRANSCRIPT[0][0] : 1740)),
    studyPlaying: false,
    loopOn: false,
    loopA: 0,
    loopB: 0,
    subOverlayOn: true,
    currentSlideSid: 1,
    lbMode: null,        // 'slide' | 'diagram'
    fitSlide: true,
    glossCat: "*",
    slideFilter: "*"
  };
  try {
    var savedRead = JSON.parse(lsGet("fpga_read_chs", "{}"));
    if (savedRead && typeof savedRead === "object") state.readMap = savedRead;
  } catch (e) { state.readMap = {}; }

  // Theme initial
  function applyTheme() {
    if (state.theme === "dark") document.documentElement.setAttribute("data-theme", "dark");
    else document.documentElement.removeAttribute("data-theme");
    var tb = $("#theme-toggle");
    if (tb) tb.textContent = state.theme === "dark" ? "Светлая тема" : "Тёмная тема";
  }

  /* ---------------- Lightbox ---------------- */
  function closeLightbox() {
    var lb = $("#lightbox");
    if (lb) lb.classList.remove("open");
    state.lbMode = null;
    document.body.style.overflow = "";
  }

  function openSlideLightbox(sid) {
    var s = SLIDE_BY_SID[Number(sid)];
    if (!s) return;
    state.lbMode = "slide";
    state.currentSlideSid = Number(sid);
    state.fitSlide = true;

    var lb = $("#lightbox");
    if (!lb) return;
    lb.classList.add("open");
    document.body.style.overflow = "hidden";

    setLbTop("Слайд " + s.sid + " — " + (s.short || s.banner || ""));
    renderLbStageSlide();

    var pageStr = (s.page !== null && s.page !== undefined)
      ? ("стр. " + s.page + " PDF")
      : "без номера страницы PDF в футере (page = null)";
    var panel = $("#lb-panel");
    var p = [];
    p.push('<div style="margin-bottom:8px;display:flex;flex-wrap:wrap;gap:8px;align-items:center;font-size:12.5px;color:var(--muted)">' +
      '<span class="badge-file">файл: ' + escHtml(s.file) + "</span>" +
      "<span>страница: <b>" + escHtml(pageStr) + "</b></span>" +
      "<span>module в каталоге: <b>" + escHtml(s.module) + "</b></span></div>");
    if (s.banner) {
      p.push('<div class="small" style="margin-bottom:10px"><b>Баннер / название на кадре:</b> ' + escHtml(s.banner) + "</div>");
    }
    if (s.pageNote) {
      p.push('<div class="note srcbox" style="margin:10px 0;padding:11px 14px"><div class="note-body">' + escHtml(s.pageNote) + "</div></div>");
    }
    if (s.onScreen && s.onScreen.length) {
      p.push('<h4 style="margin:14px 0 6px;font-size:14.5px">Что реально напечатано и видно на кадре (сверено глазами по JPG)</h4>');
      var ul = document.createElement("ul");
      ul.style.marginBottom = "10px";
      s.onScreen.forEach(function (txt) {
        var li = document.createElement("li");
        li.style.fontSize = "13.2px";
        li.textContent = txt;
        ul.appendChild(li);
      });
      p.push('<div id="lb-onscreen-slot"></div>');
    }
    if (s.analysis) {
      p.push('<h4 style="margin:14px 0 6px;font-size:14.5px">Подробный разбор слайда (включая речь лектора и ловушки титров)</h4>');
      p.push('<div class="lb-analysis">' + s.analysis + "</div>");
    }
    if (s.srcnote) {
      p.push('<div class="note srcbox" style="margin:12px 0;padding:12px 15px"><div class="note-body">' + s.srcnote + "</div></div>");
    }
    if (s.times && s.times.length) {
      p.push('<h4 style="margin:12px 0 4px;font-size:13.5px">Проверенные моменты речи по этому слайду — клик откроет строку SRT</h4>');
      p.push('<div class="tc-row">' + s.times.map(function (t) { return makeTbtn(t.s, t.label); }).join("") + "</div>");
    }
    if (panel) {
      panel.innerHTML = p.join("");
      var slot = panel.querySelector("#lb-onscreen-slot");
      if (slot) {
        slot.innerHTML = "";
        slot.style.marginBottom = "10px";
        var u2 = document.createElement("ul");
        u2.style.margin = "0";
        s.onScreen.forEach(function (txt) {
          var li = document.createElement("li");
          li.style.fontSize = "13.2px";
          li.textContent = txt;
          u2.appendChild(li);
        });
        slot.appendChild(u2);
      }
    }
  }

  function renderLbStageSlide() {
    var s = SLIDE_BY_SID[state.currentSlideSid];
    var stage = $("#lb-stage");
    if (!s || !stage) return;
    stage.innerHTML = "";
    var img = document.createElement("img");
    img.src = s.src || ("assets/slides/" + s.file);
    img.alt = "Слайд " + s.sid + ": " + (s.banner || s.short || "");
    img.id = "lb-slide-img";
    img.style.background = "#fff";
    img.style.borderRadius = "6px";
    img.style.height = "auto";
    if (state.fitSlide) {
      img.style.width = "min(1080px, 90vw)";
      img.style.maxWidth = "none";
      img.style.maxHeight = "56vh";
      img.style.objectFit = "contain";
    } else {
      img.style.maxWidth = "none";
      img.style.maxHeight = "none";
    }
    stage.appendChild(img);
    img.addEventListener("click", function () {
      toggleFit();
    });
    var fitBtn = $("#lb-fit");
    if (fitBtn) {
      fitBtn.textContent = state.fitSlide ? "Масштаб 100% (увеличить)" : "Вписать в окно";
      fitBtn.style.display = "";
    }
    var prevB = $("#lb-prev"), nextB = $("#lb-next");
    if (prevB) prevB.style.display = "";
    if (nextB) nextB.style.display = "";
  }

  function toggleFit() {
    if (state.lbMode !== "slide") return;
    state.fitSlide = !state.fitSlide;
    var img = $("#lb-slide-img");
    if (!img) return;
    if (state.fitSlide) {
      img.style.width = "min(1080px, 90vw)";
      img.style.maxHeight = "56vh";
    } else {
      var nw = img.naturalWidth || 1280;
      img.style.width = nw + "px";
      img.style.maxHeight = "none";
    }
    var fitBtn = $("#lb-fit");
    if (fitBtn) fitBtn.textContent = state.fitSlide ? "Масштаб 100% (увеличить)" : "Вписать в окно";
  }

  function setLbTop(title) {
    var t = $("#lb-title");
    if (t) t.textContent = title;
  }

  function stepSlide(dir) {
    if (state.lbMode !== "slide") return;
    var cur = Number(state.currentSlideSid);
    var next = cur + dir;
    if (next < 1) next = SLIDES.length;
    if (next > SLIDES.length) next = 1;
    openSlideLightbox(next);
  }

  function openDiagramLightbox(did) {
    var svg = DIAGRAMS[did];
    if (!svg) return;
    state.lbMode = "diagram";
    var lb = $("#lightbox");
    if (lb) {
      lb.classList.add("open");
      document.body.style.overflow = "hidden";
    }
    setLbTop("Схема курса: " + did);
    var fitBtn = $("#lb-fit"), prevB = $("#lb-prev"), nextB = $("#lb-next");
    if (fitBtn) fitBtn.style.display = "none";
    if (prevB) prevB.style.display = "none";
    if (nextB) nextB.style.display = "none";

    var stage = $("#lb-stage");
    if (stage) {
      stage.innerHTML = '<div class="lb-svg-holder" style="width:min(1120px,92vw)">' + uniquifySvgIds(svg, 'lbsvg' + (svgMountCounter++)) + "</div>";
    }
    var panel = $("#lb-panel");
    if (panel) {
      var fig = document.querySelector('.diagram-canvas[data-diagram="' + did + '"]');
      var cap = "";
      if (fig && fig.parentNode) {
        var fc = fig.parentNode.querySelector("figcaption");
        if (fc) cap = fc.textContent || "";
      }
      panel.innerHTML = "<p><b>Учебная векторная схема курса</b> (" + escHtml(did) + ") — структурное пояснение к материалу главы; исходные кадры смотрите в карточках слайдов JPG. Кнопкой <b>Esc</b> или «Закрыть ✕» можно вернуться обратно.</p>" +
        (cap ? '<p class="small muted">' + escHtml(cap.slice(0, 300)) + "</p>" : "");
    }
  }

  /* ---------------- Quiz rendering (94 total cards in DOM, 0 duplicates) ---------------- */
  var lastOrderByQid = {};

  function shuffledIndices(n, avoidKey, qid) {
    var arr = [];
    for (var i = 0; i < n; i++) arr.push(i);
    for (var k = n - 1; k > 0; k--) {
      var j = Math.floor(Math.random() * (k + 1));
      var tmp = arr[k]; arr[k] = arr[j]; arr[j] = tmp;
    }
    // Avoid giving exact same order repeatedly on retry when n > 1
    var tries = 0;
    while (tries < 15 && lastOrderByQid[qid] && lastOrderByQid[qid].join(",") === arr.join(",")) {
      for (var m = n - 1; m > 0; m--) {
        var jj = Math.floor(Math.random() * (m + 1));
        var t2 = arr[m]; arr[m] = arr[jj]; arr[jj] = t2;
      }
      tries++;
    }
    lastOrderByQid[qid] = arr.slice();
    return arr;
  }

  function renderQuizBox(quizBox) {
    if (!quizBox) return;
    var ids = [];
    try {
      ids = JSON.parse(quizBox.getAttribute("data-quiz-ids") || "[]");
    } catch (e) { ids = []; }
    var listEl = quizBox.querySelector(".quiz-list");
    if (!listEl) return;
    listEl.innerHTML = "";

    ids.forEach(function (qid) {
      var q = QUIZ_BY_ID[Number(qid)];
      if (!q) return;
      var card = document.createElement("div");
      card.className = "q-card";
      card.setAttribute("data-qid", String(q.id));
      card.setAttribute("data-ch", String(q.ch));
      card.setAttribute("data-answered", "0");

      var title = document.createElement("p");
      title.className = "q-title";
      title.textContent = q.q; // plain text (contains literal < like <½ — textContent is exact)
      card.appendChild(title);

      var optsWrap = document.createElement("div");
      optsWrap.className = "q-opts";
      var order = shuffledIndices(q.opts.length, null, q.id);
      var letters = ["А", "Б", "В", "Г", "Д", "Е"];

      order.forEach(function (origIdx, pos) {
        var b = document.createElement("button");
        b.type = "button";
        b.className = "q-opt";
        b.setAttribute("data-opt-idx", String(origIdx));
        b.setAttribute("data-ans", String(origIdx === Number(q.ans) ? "1" : "0"));

        var badge = document.createElement("span");
        badge.className = "opt-l";
        badge.textContent = letters[pos] || String(pos + 1);

        var txt = document.createElement("span");
        txt.className = "opt-txt";
        txt.textContent = String(q.opts[origIdx]);

        b.appendChild(badge);
        b.appendChild(txt);
        optsWrap.appendChild(b);
      });
      card.appendChild(optsWrap);

      var exp = document.createElement("div");
      exp.className = "q-exp";
      exp.innerHTML = q.exp || ""; // trusted HTML from our verified quiz builders (contains <b>, <br> and exact tc-btn buttons)
      card.appendChild(exp);

      var tags = document.createElement("div");
      tags.className = "q-tags";
      var leftT = document.createElement("span");
      leftT.textContent = "Вопрос №" + q.id + " из 94 · глава квиза " + q.ch;
      var verdict = document.createElement("span");
      verdict.className = "q-verdict";
      verdict.textContent = "Нажмите вариант ответа";
      tags.appendChild(leftT);
      tags.appendChild(verdict);
      card.appendChild(tags);

      listEl.appendChild(card);
    });
  }

  function answerOption(btn) {
    var card = btn.closest(".q-card");
    if (!card || card.getAttribute("data-answered") === "1") return;
    card.setAttribute("data-answered", "1");
    var chosenOrig = Number(btn.getAttribute("data-opt-idx"));
    var isCorrect = btn.getAttribute("data-ans") === "1";

    $$(".q-opt", card).forEach(function (b) {
      b.disabled = true;
      var orig = Number(b.getAttribute("data-opt-idx"));
      if (orig === Number(b.getAttribute("data-opt-idx")) && b.getAttribute("data-ans") === "1") {
        b.classList.add("is-correct");
      }
      // Ensure the actual correct answer (q.ans) is marked green too
    });
    // Find correct option explicitly from data-ans flag
    var correctBtn = $(".q-opt[data-ans='1']", card);
    if (correctBtn) correctBtn.classList.add("is-correct");
    if (!isCorrect) btn.classList.add("is-wrong");

    var exp = $(".q-exp", card);
    if (exp) exp.classList.add("show");
    var verdict = $(".q-verdict", card);
    if (verdict) verdict.textContent = isCorrect ? "✓ Верно!" : ("✗ Неверно (верный ответ подсвечен зелёным)");

    // If explanation contains tc-btn time links, ensure they are clickable (delegation handles them)
  }

  /* ---------------- Mount all 10 chapters and quiz boxes ---------------- */
  var quizHolders = {};   // n -> holder div inside chapter .chapter-body
  var widgetHomeSlots = {}; // wid -> anchor div inside its home chapter

  var CH_CURATED_TIMES = {
    1: [[1740.0, "первая строка русских субтитров"], [2392.56, "про файл DXF"], [2702.06, "75 Ω и расстояние до опорного слоя"]],
    2: [[3511.26, "начало блока питания"], [3710.74, "три фактора потребления FPGA"], [4067.4, "шина VCCO банков ввода-вывода"]],
    3: [[3511.26, "начало расчёта питания платы"], [3710.74, "три источника тока FPGA (выводы, логика, частота)"], [3739.38, "XPE Spreadsheets — оценка потребления в Excel"]],
    4: [[5054.36, "объяснение LDO"], [5103.78, "Dropout 300 мВ: 3,6 В на входе"], [5775.12, "Buck и высокий КПД"]],
    5: [[5873.98, "стандарты и модули Point of Load"], [6043.42, "дерево напряжений (Power Tree)"], [7059.76, "что такое PSRR"]],
    6: [[5775.12, "когда ставят Buck-конвертор"], [5810.26, "Buck для ядра с высокими токами"], [7788.32, "TPS75003 — несколько преобразователей в одном чипе"]],
    7: [[7042.1, "разбор графика PSRR"], [6992.26, "корпус 0402 на 1 А"], [7586.44, "почему шум цифры мешает аналогу и ADC"]],
    8: [[7788.32, "TPS75003"], [7963.32, "Power Manager и ловушка «Multisim»"], [8148.46, "классная задача без внешнего компонента"], [8815.8, "максимум Vcc + 0,3 В"]],
    9: [[9026.5, "осцилляторы — критичные компоненты"], [9141.7, "System Synchronous"], [9699.86, "окно 6,5 нс"], [9780.84, "skew — перекос тактовых сигналов"]],
    10: [[10169.7, "ток перехода зависит от диаметра и длины"], [10234.1, "3 ампера через 4–5 vias"], [10454.54, "программа бесплатная"]]
  };

  function buildChaptersDOM() {
    var root = $("#chapters-root");
    if (!root) return;
    root.innerHTML = "";

    CHAPTERS.forEach(function (ch) {
      var n = Number(ch.n);
      var art = document.createElement("article");
      art.className = "chap-view";
      art.id = "ch-" + n;
      art.setAttribute("data-chapter", String(n));
      art.hidden = true;

      var hero = document.createElement("div");
      hero.className = "ch-hero";

      var kick = document.createElement("div");
      kick.className = "ch-kicker";
      kick.textContent = "Глава " + n + " из 10 · Курс «FPGA Power Supply»";
      hero.appendChild(kick);

      var h1 = document.createElement("h1");
      h1.textContent = ch.title;
      hero.appendChild(h1);

      var lead = document.createElement("p");
      lead.className = "ch-lead";
      lead.textContent = ch.lead;
      hero.appendChild(lead);

      var goals = document.createElement("div");
      goals.className = "ch-goals";
      (ch.goals || []).forEach(function (g) {
        var s = document.createElement("span");
        s.className = "goal-chip";
        s.textContent = g;
        goals.appendChild(s);
      });
      hero.appendChild(goals);

      // Time buttons to verified SRT starts
      var tRow = document.createElement("div");
      tRow.className = "tc-row";
      tRow.innerHTML = (CH_CURATED_TIMES[n] || []).map(function (pair) {
        return makeTbtn(pair[0], pair[1]);
      }).join("");
      hero.appendChild(tRow);

      // Honest note on module linkage
      var rel = document.createElement("p");
      rel.className = "small muted";
      if (ch.slideIds && ch.slideIds.length) {
        rel.innerHTML = "Основные кадры этой главы: JPG " + ch.slideIds.map(function (x) { return "#" + x; }).join(", ") + " (поле module в каталоге равно " + n + ") — каждый показан в тексте ниже и открывается крупно с разбором по клику.";
      } else {
        var modNums = Array.from(new Set(SLIDES.map(function (s) { return s.module; }))).sort(function (a, b) { return a - b; });
        rel.innerHTML = "В каталоге привязки слайдов <code>module = " + n + "</code> не встречается ни у одного JPG (какие значения <code>module</code> есть в каталоге: " + modNums.join(", ") + "). Поэтому в главе " + n + " нет отдельного блока «слоты module=" + n + "», но связанные с ней кадры презентации открываются кнопками «Открыть кадр…» прямо в тексте — у каждого свой подробный разбор!";
      }
      hero.appendChild(rel);
      art.appendChild(hero);

      // TOC built from chapter h2 headings inside a temporary container
      var bodyWrap = document.createElement("div");
      bodyWrap.className = "chapter-body";
      bodyWrap.innerHTML = ch.html;

      var h2s = $$("h2", bodyWrap);
      if (h2s.length) {
        var toc = document.createElement("details");
        toc.className = "toc-box";
        toc.open = true;
        var sum = document.createElement("summary");
        sum.textContent = "Содержание главы " + n + " (" + h2s.length + " разделов + квиз)";
        toc.appendChild(sum);
        var links = document.createElement("div");
        links.className = "toc-links";
        h2s.forEach(function (h, idx) {
          if (!h.id) h.id = "ch" + n + "-sec-" + (idx + 1);
          var a = document.createElement("a");
          a.href = "#" + h.id;
          a.setAttribute("data-inpage", h.id);
          a.textContent = h.textContent.replace(/\s*/, "");
          links.appendChild(a);
        });
        toc.appendChild(links);
        bodyWrap.insertBefore(toc, bodyWrap.firstChild);
      }

      // Quiz holder (keeps quiz-ch-N inside its chapter by default)
      var quizEl = bodyWrap.querySelector("#quiz-ch-" + n);
      var holder = document.createElement("div");
      holder.className = "quiz-holder";
      holder.setAttribute("data-holder-for", String(n));
      if (quizEl) {
        quizEl.parentNode.insertBefore(holder, quizEl);
        holder.appendChild(quizEl);
      }
      quizHolders[n] = holder;

      // Remember home anchor for every widget-box in this chapter so practice can temporarily host it
      $$(".widget-box[id]", bodyWrap).forEach(function (wb) {
        var wid = wb.id.replace(/^w-/, "");
        var slot = document.createElement("div");
        slot.className = "widget-home-slot";
        slot.setAttribute("data-widget-home", wid);
        wb.parentNode.insertBefore(slot, wb);
        slot.appendChild(wb);
        widgetHomeSlots[wid] = slot;
      });

      art.appendChild(bodyWrap);

      // Footer navigation + mark read button
      var foot = document.createElement("div");
      foot.className = "ch-footer";
      var prevHtml = n > 1
        ? '<button type="button" class="btn" data-goto-ch="' + (n - 1) + '">← Глава ' + (n - 1) + "</button>"
        : '<button type="button" class="btn" disabled>← Это первая глава</button>';
      var nextHtml = n < 10
        ? '<button type="button" class="btn btn-primary" data-goto-ch="' + (n + 1) + '">Глава ' + (n + 1) + " →</button>"
        : '<button type="button" class="btn btn-primary" data-nav="quizzes">Пройти все квизы →</button>';
      foot.innerHTML = prevHtml +
        '<button type="button" class="btn read-done-btn" data-read-ch="' + n + '">Отметить главу прочитанной ✓</button>' +
        '<button type="button" class="btn" data-scroll-quiz="' + n + '">К квизу главы (' + (ch.quizIds ? ch.quizIds.length : 0) + " вопросов)</button>" +
        nextHtml;
      art.appendChild(foot);

      root.appendChild(art);

      // Render its quiz cards inside the chapter quiz block
      var qbox = art.querySelector("#quiz-ch-" + n);
      renderQuizBox(qbox);
    });
    updateReadUI();
  }

  function placeAllQuizzesInChapters() {
    for (var n = 1; n <= 10; n++) {
      var qz = document.getElementById("quiz-ch-" + n);
      if (qz && quizHolders[n] && qz.parentNode !== quizHolders[n]) {
        quizHolders[n].appendChild(qz);
      }
      if (qz) qz.hidden = false;
    }
  }

  function placeAllQuizzesOnBoard() {
    var board = $("#quiz-board");
    if (!board) return;
    CHAPTERS.forEach(function (ch) {
      var n = Number(ch.n);
      var qz = document.getElementById("quiz-ch-" + n);
      if (!qz) return;
      board.appendChild(qz);
      qz.hidden = false;

      // Ensure there is a small chapter context line above the quiz block inside a wrapper? No: use CSS order inside board.
      // Instead of wrappers (which would clutter moving), each quiz block already has <h2>Проверь себя — квиз главы N (X вопросов)</h2>.
    });
  }

  /* ---------------- Practice section and widget docking ---------------- */
  var dockedSet = {};

  function updateDockNote() {
    var note = $("#practice-dock-note");
    if (!note) return;
    var keys = Object.keys(dockedSet).filter(function (k) { return dockedSet[k]; });
    if (!keys.length) {
      note.innerHTML = "Сейчас все 8 калькуляторов стоят на своих родных местах в главах 3, 4, 6, 7, 8, 9 и 10. Нажмите любую синюю кнопку «Добавить: …» выше — и нужный калькулятор появится прямо здесь (например «Добавить: Калькулятор Saturn (гл. 10)»), а затем его можно вернуть кнопкой «Вернуть все виджеты в главы».";
    } else {
      var names = keys.map(function (k) { return "#w-" + k; }).join(", ");
      note.innerHTML = "Сейчас прямо на этой полке работают живые калькуляторы: <b>" + escHtml(names) + "</b>. Вы можете добавить сюда ещё модели кнопками выше или вернуть все на родные места кнопкой «Вернуть все виджеты в главы».";
    }
  }

  function dockWidget(wid) {
    var box = document.getElementById("w-" + wid);
    var dock = $("#practice-widget-dock");
    if (!box || !dock) return;
    // If box is inside an article, bring practice view forward so user sees it
    openView("practice", false);
    dock.appendChild(box);
    box.hidden = false;
    dockedSet[wid] = true;
    updateDockNote();
    setTimeout(function () {
      try { box.scrollIntoView({ behavior: "instant", block: "start" }); } catch (e) { box.scrollIntoView(); }
    }, 30);
  }

  function restoreAllWidgets() {
    Object.keys(widgetHomeSlots).forEach(function (wid) {
      var box = document.getElementById("w-" + wid);
      var slot = widgetHomeSlots[wid];
      if (box && slot && box.parentNode !== slot) slot.appendChild(box);
    });
    dockedSet = {};
    updateDockNote();
  }

  /* ---------------- Gallery (27 slides) ---------------- */
  function buildSlidesGallery() {
    var grid = $("#slides-grid");
    if (!grid) return;
    grid.innerHTML = "";
    SLIDES.forEach(function (s) {
      var card = document.createElement("div");
      card.className = "gal-card";
      card.setAttribute("data-sid", String(s.sid));
      card.setAttribute("data-mod", String(s.module));
      card.setAttribute("data-search", (String(s.sid) + " " + (s.banner || "") + " " + (s.short || "") + " " + (s.file || "") + " " + (s.onScreen || []).join(" ")).toLowerCase());

      var fig = document.createElement("figure");
      fig.className = "slide-fig";
      fig.setAttribute("data-slide-open", String(s.sid));
      fig.style.margin = "0";

      var th = document.createElement("div");
      th.className = "slide-thumb";
      var img = document.createElement("img");
      img.src = s.src || ("assets/slides/" + s.file);
      img.alt = "Слайд " + s.sid + " — " + (s.banner || s.short || "");
      img.loading = "lazy";
      th.appendChild(img);
      fig.appendChild(th);

      var cap = document.createElement("figcaption");
      cap.className = "sfig-cap";
      var leftS = document.createElement("span");
      leftS.innerHTML = "<b>Слайд " + escHtml(s.sid) + "</b> · " + escHtml(s.short || s.banner || "");
      var rightS = document.createElement("span");
      rightS.className = "open-hint";
      rightS.textContent = "Крупно + разбор ↗";
      cap.appendChild(leftS);
      cap.appendChild(rightS);
      fig.appendChild(cap);
      card.appendChild(fig);

      var meta = document.createElement("div");
      meta.className = "gal-meta";
      var pg = (s.page !== null && s.page !== undefined) ? ("стр. " + s.page) : "стр. PDF нет (page=None)";
      meta.innerHTML = '<span class="badge-file">' + escHtml(s.file) + "</span><span>" + escHtml(pg) + "</span>";
      card.appendChild(meta);

      grid.appendChild(card);
    });

    // Filter pills for module values present in catalog (honest labeling)
    var mods = Array.from(new Set(SLIDES.map(function (s) { return Number(s.module); }))).sort(function (a, b) { return a - b; });
    var pills = $("#slides-pills");
    if (pills) {
      var ph = '<button type="button" class="pill active" data-slide-mod="*">Все 27 слайдов</button>';
      mods.forEach(function (m) {
        var cnt = SLIDES.filter(function (s) { return Number(s.module) === m; }).length;
        var names = SLIDES.filter(function (s) { return Number(s.module) === m; }).map(function (s) { return s.sid; }).join(", ");
        ph += '<button type="button" class="pill" data-slide-mod="' + m + '" title="JPG № ' + names + '">module=' + m + " (" + cnt + ")</button>";
      });
      pills.innerHTML = ph;
    }
    filterSlides();
  }

  function filterSlides() {
    var inp = $("#slides-search");
    var q = inp ? String(inp.value || "").trim().toLowerCase() : "";
    var cards = $$("#slides-grid .gal-card");
    var shown = 0;
    cards.forEach(function (c) {
      var mOk = state.slideFilter === "*" || Number(c.getAttribute("data-mod")) === Number(state.slideFilter);
      var tOk = !q || (c.getAttribute("data-search") || "").indexOf(q) >= 0 || (c.textContent || "").toLowerCase().indexOf(q) >= 0;
      var ok = mOk && tOk;
      c.style.display = ok ? "" : "none";
      if (ok) shown++;
    });
    var cnt = $("#slides-count");
    if (cnt) cnt.textContent = "Показано " + shown + " из " + SLIDES.length + " JPG";
  }

  /* ---------------- Glossary (77 terms in 7 categories) ---------------- */
  function buildGlossary() {
    var pills = $("#gloss-pills");
    if (pills) {
      var h = '<button type="button" class="pill active" data-gcat="*">Все термины (' + GLOSSARY.length + ")</button>";
      GLOSS_CATS.forEach(function (cat) {
        var cnt = GLOSSARY.filter(function (g) { return (g.cat || g.category) === cat; }).length;
        h += '<button type="button" class="pill" data-gcat="' + escHtml(cat) + '">' + escHtml(cat) + " (" + cnt + ")</button>";
      });
      pills.innerHTML = h;
    }
    var grid = $("#gloss-grid");
    if (grid) {
      grid.innerHTML = "";
      GLOSSARY.forEach(function (g, idx) {
        var card = document.createElement("div");
        card.className = "gloss-card";
        card.setAttribute("data-gidx", String(idx));
        card.setAttribute("data-cat", String(g.cat || g.category || ""));
        card.setAttribute("data-search", (g.term + " " + (g.cat || g.category) + " " + g.def).toLowerCase());

        var h4 = document.createElement("h4");
        h4.className = "gloss-term";
        h4.textContent = g.term;
        card.appendChild(h4);

        var catS = document.createElement("span");
        catS.className = "gloss-cat";
        catS.textContent = g.cat || g.category || "";
        card.appendChild(catS);

        var p = document.createElement("p");
        p.className = "gloss-def";
        p.style.marginTop = "8px";
        p.textContent = g.def;
        card.appendChild(p);

        grid.appendChild(card);
      });
    }
    filterGlossary();
  }

  function filterGlossary() {
    var inp = $("#gloss-search");
    var qRaw = inp ? String(inp.value || "").trim() : "";
    var q = qRaw.toLowerCase();
    var cards = $$("#gloss-grid .gloss-card");
    var shown = 0;
    cards.forEach(function (c) {
      var idx = Number(c.getAttribute("data-gidx"));
      var g = GLOSSARY[idx];
      var cOk = state.glossCat === "*" || c.getAttribute("data-cat") === state.glossCat;
      var tOk = !q || (c.getAttribute("data-search") || "").indexOf(q) >= 0;
      var ok = cOk && tOk;
      c.style.display = ok ? "" : "none";
      if (ok) shown++;
      if (g) {
        var termH = $(".gloss-term", c);
        var defP = $(".gloss-def", c);
        if (q) {
          if (termH) termH.innerHTML = highlightEsc(g.term, qRaw);
          if (defP) defP.innerHTML = highlightEsc(g.def, qRaw);
        } else {
          if (termH) termH.textContent = g.term;
          if (defP) defP.textContent = g.def;
        }
      }
    });
    var cnt = $("#gloss-count");
    if (cnt) cnt.textContent = "Показано " + shown + " из " + GLOSSARY.length + " терминов";
  }

  function highlightEsc(text, rawQ) {
    var sEsc = escHtml(text);
    if (!rawQ) return sEsc;
    var qEsc = escHtml(rawQ);
    if (!qEsc) return sEsc;
    // Case-insensitive replace on escaped strings (safe for HTML entities only if q doesn't start with &, good enough for normal words; fallback exact slice)
    try {
      var re = new RegExp(qEsc.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"), "gi");
      return sEsc.replace(re, function (m) { return '<mark class="hl">' + m + "</mark>"; });
    } catch (e) {
      return sEsc;
    }
  }

  /* ---------------- Transcript (1754 rows in DOM from startup) + timeline + study transport ---------------- */
  var trRowEls = [];
  var trByStart = {};
  var curHighlightedRow = null;

  function buildTranscriptDOM() {
    var list = $("#tr-list");
    if (!list) return;
    list.innerHTML = "";
    var frag = document.createDocumentFragment();
    trRowEls = [];
    trByStart = {};
    for (var i = 0; i < TRANSCRIPT.length; i++) {
      var row = TRANSCRIPT[i];
      var st = Number(row[0]);
      var div = document.createElement("div");
      div.className = "tr-row";
      div.setAttribute("data-t", tAttrNum(st));
      div.setAttribute("data-end", String(row[1]));
      div.setAttribute("data-i", String(i));

      var tspan = document.createElement("span");
      tspan.className = "tr-time";
      tspan.textContent = hmsFloor(st);

      var xspan = document.createElement("span");
      xspan.className = "tr-text";
      xspan.textContent = row[2]; // verbatim ASR text via textContent (0 HTML side-effects)

      div.appendChild(tspan);
      div.appendChild(xspan);
      frag.appendChild(div);
      trRowEls.push(div);
      trByStart[String(st)] = div;
    }
    list.appendChild(frag);

    var info = $("#tr-total-info");
    if (info) {
      info.textContent = "Всего строк субтитров в базе: " + TRANSCRIPT.length + " (покрытие " + (T_META.startLabel || "00:29:00") + "–" + (T_META.endLabel || "02:55:55") + "; дословный ASR + машинный перевод, без склеек).";
    }

    // Timeline bar segments
    var tbar = $("#timeline-bar");
    if (tbar && TIMELINE.length) {
      tbar.innerHTML = "";
      var startBound = Number(T_META.firstSec || TRANSCRIPT[0][0]);
      var endBound = Number(CMETA.timelineEnd || T_META.lastSec || TRANSCRIPT[TRANSCRIPT.length - 1][1]);
      TIMELINE.forEach(function (seg, idx) {
        var segEnd = idx + 1 < TIMELINE.length ? Number(TIMELINE[idx + 1].start) : endBound;
        var dur = Math.max(1, segEnd - Number(seg.start));
        var b = document.createElement("button");
        b.type = "button";
        b.className = "tl-seg";
        b.setAttribute("data-goto-t", tAttrNum(seg.start));
        b.style.background = seg.color || "#2563eb";
        b.style.flex = String(dur) + " 1 0";
        b.title = hmsFloor(seg.start) + " — " + seg.title + " (Глава " + seg.ch + ")";
        b.textContent = seg.short || seg.title;
        tbar.appendChild(b);
      });
    }

    // Study slider bounds
    var sl = $("#study-slider");
    if (sl) {
      sl.min = String(startBoundSafe());
      sl.max = String(Number(CMETA.timelineEnd || T_META.lastSec || TRANSCRIPT[TRANSCRIPT.length - 1][1]).toFixed(2));
      sl.step = "0.5";
      sl.value = String(state.studyT);
    }
    updateStudyUI();
  }

  function startBoundSafe() {
    return Number(CMETA.transcriptFirst || T_META.firstSec || (TRANSCRIPT[0] ? TRANSCRIPT[0][0] : 1740));
  }
  function endBoundSafe() {
    return Number(CMETA.timelineEnd || T_META.lastSec || (TRANSCRIPT[TRANSCRIPT.length - 1] ? TRANSCRIPT[TRANSCRIPT.length - 1][1] : 10555.22));
  }

  function updateStudyUI() {
    var disp = $("#cur-time-display");
    var sl = $("#study-slider");
    if (disp) {
      var info = nearestRow(state.studyT);
      var exact = info ? Number(info.row[0]) : state.studyT;
      disp.textContent = hmsFloor(exact) + " · старт SRT " + exact + " с";
    }
    if (sl) sl.value = String(state.studyT);

    // Find current cue by start <= studyT < next start (or exact nearest)
    var idx = 0;
    for (var i = 0; i < TRANSCRIPT.length; i++) {
      if (Number(TRANSCRIPT[i][0]) <= state.studyT + 1e-6) idx = i; else break;
    }
    var row = TRANSCRIPT[idx];
    if (row) {
      var subT = $("#sub-overlay-text");
      if (subT) subT.textContent = row[2];
      var ov = $("#sub-overlay");
      if (ov) ov.style.display = state.subOverlayOn ? "" : "none";
      var targetEl = trRowEls[idx];
      if (curHighlightedRow && curHighlightedRow !== targetEl) {
        curHighlightedRow.classList.remove("current");
      }
      curHighlightedRow = targetEl || null;
      if (targetEl) targetEl.classList.add("current");
    }
  }

  function highlightExactRow(sec, scrollIntoMiddle) {
    var info = nearestRow(sec);
    if (!info) return null;
    var exact = Number(info.row[0]);
    var el = trByStart[String(exact)];
    if (!el && info.idx < trRowEls.length) el = trRowEls[info.idx];

    // Clear search filter if target row hidden by filter
    var searchInp = $("#tr-search");
    if (el && el.style.display === "none") {
      if (searchInp) searchInp.value = "";
      filterTranscript();
    }
    if (curHighlightedRow) curHighlightedRow.classList.remove("current");
    if (el) {
      el.classList.add("current");
      curHighlightedRow = el;
      if (scrollIntoMiddle) {
        try { el.scrollIntoView({ behavior: "instant", block: "center" }); } catch (e) { el.scrollIntoView(); }
      }
    }
    state.studyT = exact;
    updateStudyUI();
    if (el) {
      el.classList.add("current"); // updateStudyUI may pick neighbor at boundary; keep exact cue highlighted
      curHighlightedRow = el;
      var subT = $("#sub-overlay-text");
      if (subT) subT.textContent = info.row[2];
      var disp = $("#cur-time-display");
      if (disp) disp.textContent = hmsFloor(exact) + " · старт SRT " + exact + " с";
      var sl = $("#study-slider");
      if (sl) sl.value = String(exact);
    }
    return el;
  }

  function filterTranscript() {
    var inp = $("#tr-search");
    var q = inp ? String(inp.value || "").trim().toLowerCase() : "";
    var shown = 0;
    for (var i = 0; i < TRANSCRIPT.length; i++) {
      var el = trRowEls[i];
      if (!el) continue;
      if (!q) {
        el.style.display = "";
        shown++;
      } else {
        var txt = String(TRANSCRIPT[i][2]).toLowerCase();
        var tm = hmsFloor(TRANSCRIPT[i][0]);
        var ok = txt.indexOf(q) >= 0 || tm.indexOf(q) >= 0;
        el.style.display = ok ? "" : "none";
        if (ok) shown++;
      }
    }
    var cEl = $("#tr-count");
    if (cEl) cEl.textContent = q ? ("Найдено строк: " + shown + " из " + TRANSCRIPT.length) : ("Показаны все строки (" + TRANSCRIPT.length + ")");
  }

  function goToTime(sec) {
    closeLightbox();
    if (state.view !== "video") openView("video", true);
    var el = highlightExactRow(sec, true);
    var info = nearestRow(sec);
    var exact = info ? Number(info.row[0]) : Number(sec);
    showToast("Строка SRT с началом " + hmsFloor(exact) + " (" + exact + " с). Таймкод можно ввести и в окне Google Drive.");
    // Sync local HTML5 video element if user attached one
    var v = $("#local-video-el");
    if (v && v.tagName === "VIDEO") {
      try { v.currentTime = exact; } catch (e) { /* ignore */ }
    }
    return el;
  }

  function showToast(msg) {
    var t = $("#toast");
    if (!t) return;
    t.textContent = msg;
    t.classList.add("show");
    clearTimeout(showToast._timer);
    showToast._timer = setTimeout(function () { t.classList.remove("show"); }, 2400);
  }

  function studyTick() {
    if (!state.studyPlaying) return;
    state.studyT += 1.0; // advance by 1s of transcript time per tick (setInterval 100ms would need fractional; use rAF below)
    updateStudyUI();
    if (state.loopOn && state.studyT > state.loopB) {
      state.studyT = state.loopA;
      highlightExactRow(state.studyT, true);
    }
    if (state.studyT >= endBoundSafe()) {
      state.studyT = endBoundSafe();
      state.studyPlaying = false;
      updateStudyBtn();
    }
  }

  var studyTimerId = null;
  function updateStudyBtn() {
    var b = $("#study-play");
    if (b) b.textContent = state.studyPlaying ? "⏸ Пауза маркера" : "▶ Пуск маркера субтитров";
  }
  function startStudyTimer() {
    if (studyTimerId) clearInterval(studyTimerId);
    studyTimerId = setInterval(function () {
      if (!state.studyPlaying) return;
      var dt = 0.25; // 4 ticks per real second = 1x of transcript timing? Let's advance by 0.5s per 125ms tick -> below set interval 250ms and +0.25s gives 1x real time! Actually interval 250ms -> +0.25s is 1x!
      state.studyT += dt;
      if (state.loopOn && state.studyT >= state.loopB) {
        state.studyT = state.loopA;
      }
      if (state.studyT >= endBoundSafe()) {
        state.studyT = endBoundSafe();
        state.studyPlaying = false;
        updateStudyBtn();
      }
      updateStudyUI();
    }, 250);
  }

  /* ---------------- Routing between views ---------------- */
  var VALID_VIEWS = { home: 1, slides: 1, quizzes: 1, glossary: 1, practice: 1, video: 1 };

  function updateReadUI() {
    var done = 0;
    for (var n = 1; n <= 10; n++) if (state.readMap[n]) done++;
    var bar = $("#prog-bar");
    var lbl = $("#prog-label");
    if (bar) bar.style.width = ((done / 10) * 100) + "%";
    if (lbl) lbl.textContent = "Прочитано глав: " + done + " из 10";

    $$(".sb-link[data-ch]").forEach(function (a) {
      var chN = Number(a.getAttribute("data-ch"));
      var chk = a.querySelector(".sb-check");
      if (state.readMap[chN]) {
        if (!chk) {
          chk = document.createElement("span");
          chk.className = "sb-check";
          chk.textContent = "✓";
          a.appendChild(chk);
        }
      } else if (chk) {
        chk.remove();
      }
    });

    $$("[data-read-ch]").forEach(function (btn) {
      var n = Number(btn.getAttribute("data-read-ch"));
      var isDone = !!state.readMap[n];
      btn.classList.toggle("is-done", isDone);
      btn.textContent = isDone ? "Глава прочитана ✓ (снять отметку)" : "Отметить главу прочитанной ✓";
    });

    var homeProg = $("#home-progress-text");
    if (homeProg) homeProg.textContent = "Вы отметили как прочитанные " + done + " из 10 глав.";
  }

  function toggleRead(n) {
    if (state.readMap[n]) delete state.readMap[n]; else state.readMap[n] = true;
    lsSet("fpga_read_chs", JSON.stringify(state.readMap));
    updateReadUI();
  }

  function closeMobileSidebar() {
    var sb = $("#sidebar");
    if (sb) sb.classList.remove("open");
    var sc = $("#sb-scrim");
    if (sc) sc.classList.remove("show");
  }

  function markSidebarActive(key) {
    $$(".sb-link").forEach(function (a) {
      var nav = a.getAttribute("data-nav");
      var chN = a.getAttribute("data-ch");
      var active = (key.type === "ch" && nav === "ch" && Number(chN) === key.ch) ||
                   (key.type === "view" && nav === key.view);
      a.classList.toggle("active", active);
    });
  }

  function openView(name, updateHash) {
    if (!VALID_VIEWS[name]) name = "home";
    closeMobileSidebar();
    closeLightbox();

    // Hide chapter articles
    $$("#chapters-root .chap-view").forEach(function (art) { art.hidden = true; });

    // Switch visible top-level view
    $$(".main-view").forEach(function (v) {
      if (v.id === "chapters-shell") return;
      v.hidden = (v.id !== "view-" + name);
    });
    var shell = $("#chapters-shell");
    if (shell) shell.hidden = true;

    state.view = name;

    if (name === "quizzes") {
      placeAllQuizzesOnBoard();
      applyQuizBoardFilter(state.quizBoardCh || 0);
    } else {
      placeAllQuizzesInChapters();
    }

    // If leaving practice, make sure widgets live in their home chapters so any chapter test finds them there
    if (name !== "practice") restoreAllWidgets();

    markSidebarActive({ type: "view", view: name });
    var crumbs = {
      home: "Главная · Обзор курса",
      slides: "Слайды · 27 исходных JPG кадров с разбором",
      quizzes: "Квизы · все 94 вопроса по главам",
      glossary: "Глоссарий · 77 терминов в 7 категориях",
      practice: "Практика · разборы расчётов, классная задача MIC68200 и домашка из речи",
      video: "Видео и транскрипт · 1754 строки SRT"
    };
    var cr = $("#topbar-crumbs");
    if (cr) cr.textContent = crumbs[name] || name;

    if (updateHash !== false) {
      var targetHash = "#/" + name;
      if (window.location.hash !== targetHash) {
        try { history.replaceState(null, "", targetHash); } catch (e) { /* file:// quirks */ }
      }
    }
    try { window.scrollTo({ top: 0, behavior: "instant" }); } catch (e) { window.scrollTo(0, 0); }
  }

  function openChapter(n, updateHash) {
    n = Number(n);
    if (!n || n < 1 || n > 10) n = 1;
    closeMobileSidebar();
    closeLightbox();
    restoreAllWidgets();

    $$(".main-view").forEach(function (v) { if (v.id !== "chapters-shell") v.hidden = true; });
    var shell = $("#chapters-shell");
    if (shell) shell.hidden = false;
    $$("#chapters-root .chap-view").forEach(function (art) {
      art.hidden = Number(art.getAttribute("data-chapter")) !== n;
    });
    // Ensure this chapter's quiz is home inside this chapter and visible
    placeAllQuizzesInChapters();

    state.view = "ch";
    state.ch = n;
    markSidebarActive({ type: "ch", ch: n });
    var cMeta = CHAPTERS.filter(function (c) { return Number(c.n) === n; })[0];
    var cr = $("#topbar-crumbs");
    if (cr) cr.textContent = "Глава " + n + " из 10 · " + (cMeta ? cMeta.short : "");

    if (updateHash !== false) {
      var th = "#/ch/" + n;
      if (window.location.hash !== th) {
        try { history.replaceState(null, "", th); } catch (e) { /* ignore */ }
      }
    }
    try { window.scrollTo({ top: 0, behavior: "instant" }); } catch (e) { window.scrollTo(0, 0); }
  }

  var quizFilterPillsRendered = false;
  function ensureQuizBoardPills() {
    var host = $("#quiz-filter-pills");
    if (!host) return;
    host.innerHTML = "";
    var all = document.createElement("button");
    all.type = "button";
    all.className = "pill" + ((state.quizBoardCh || 0) === 0 ? " active" : "");
    all.setAttribute("data-qf-ch", "0");
    all.textContent = "Все 10 глав (94 вопроса)";
    host.appendChild(all);
    CHAPTERS.forEach(function (c) {
      var b = document.createElement("button");
      b.type = "button";
      b.className = "pill" + ((state.quizBoardCh || 0) === Number(c.n) ? " active" : "");
      b.setAttribute("data-qf-ch", String(c.n));
      b.textContent = "Глава " + c.n + " (" + (c.quizIds ? c.quizIds.length : 0) + ")";
      host.appendChild(b);
    });
    quizFilterPillsRendered = true;
  }

  function applyQuizBoardFilter(chNum) {
    state.quizBoardCh = Number(chNum) || 0;
    for (var n = 1; n <= 10; n++) {
      var qz = document.getElementById("quiz-ch-" + n);
      if (!qz) continue;
      // Keep on board or hidden; if board is used they stay children of board
      qz.hidden = (state.quizBoardCh !== 0 && n !== state.quizBoardCh);
      qz.style.display = qz.hidden ? "none" : "";
    }
    ensureQuizBoardPills();
  }

  function routeFromHash() {
    var h = String(window.location.hash || "");
    if (h.indexOf("#/ch/") === 0) {
      var n = parseInt(h.replace("#/ch/", ""), 10);
      openChapter(n || 1, false);
      return;
    }
    if (h.indexOf("#/") === 0) {
      var v = h.slice(2).split(/[?&]/)[0];
      if (VALID_VIEWS[v]) { openView(v, false); return; }
    }
    openView("home", false);
  }

  /* ---------------- Home chapter cards ---------------- */
  function buildHomeCards() {
    var grid = $("#home-mod-grid");
    if (!grid) return;
    grid.innerHTML = "";
    CHAPTERS.forEach(function (ch) {
      var a = document.createElement("a");
      a.className = "mod-card";
      a.href = "#/ch/" + ch.n;
      a.setAttribute("data-home-ch", String(ch.n));
      a.setAttribute("data-slide-count", String((ch.slideIds || []).length));

      var slCount = (ch.slideIds || []).length;
      var slTxt = slCount > 0 ? ("кадров в главе: " + slCount) : "кадры по кнопкам в тексте";
      a.innerHTML =
        '<div class="mod-top"><span class="mod-tag">Глава ' + ch.n + '</span><span class="mod-status">' + escHtml(slTxt) + '</span></div>' +
        '<h3>' + escHtml(ch.short) + '</h3>' +
        '<p>' + escHtml(ch.lead.slice(0, 175)) + '…</p>' +
        '<div class="mod-foot"><span>Вопросов квиза: <b>' + (ch.quizIds ? ch.quizIds.length : 0) + '</b></span><span>Открыть главу →</span></div>';
      grid.appendChild(a);
    });
    updateReadUI();
  }

  /* ---------------- Local HTML5 video support ---------------- */
  var localVideoURL = null;
  function mountLocalVideoFile(file) {
    if (!file) return;
    var wrap = $("#video-stage-box");
    if (!wrap) return;
    var ph = $("#video-placeholder");
    if (ph) ph.style.display = "none";
    // Remove Drive iframe if one was inserted by click
    var oldIframe = $("#drive-iframe");
    if (oldIframe) oldIframe.remove();
    var oldVid = $("#local-video-el");
    if (oldVid) oldVid.remove();
    if (localVideoURL) {
      try { URL.revokeObjectURL(localVideoURL); } catch (e) { /* ignore */ }
    }
    localVideoURL = URL.createObjectURL(file);
    var v = document.createElement("video");
    v.id = "local-video-el";
    v.src = localVideoURL;
    v.controls = true;
    v.playsInline = true;
    v.style.width = "100%";
    v.style.height = "100%";
    v.style.background = "#000";
    wrap.insertBefore(v, wrap.firstChild);
    // Sync studyT and highlight rows on local video timeupdate!
    v.addEventListener("timeupdate", function () {
      if (v.currentTime >= startBoundSafe() - 2) {
        state.studyT = v.currentTime;
        updateStudyUI();
      }
    });
    showToast("Локальный видеофайл открыт — субтитры и строки SRT синхронизируются с таймкодом видео!");
  }

  /* ---------------- Wire events (delegation where needed) ---------------- */
  function bindEvents() {
    // Global click delegation
    document.addEventListener("click", function (ev) {
      var t = ev.target;
      if (!t || !t.closest) return;

      // 1. Quiz option click
      var optBtn = t.closest(".q-opt");
      if (optBtn) {
        ev.preventDefault();
        ev.stopPropagation();
        answerOption(optBtn);
        return;
      }
      // 2. Quiz retry button
      var retry = t.closest(".quiz-retry");
      if (retry) {
        ev.preventDefault();
        ev.stopPropagation();
        var qbox = retry.closest(".chapter-quiz");
        renderQuizBox(qbox);
        showToast("Вопросы и варианты ответов этой главы перемешаны заново!");
        return;
      }

      // 3. Quiz board filter pills
      var qf = t.closest("[data-qf-ch]");
      if (qf) {
        ev.preventDefault();
        applyQuizBoardFilter(parseInt(qf.getAttribute("data-qf-ch"), 10) || 0);
        return;
      }

      // 4. Time jump buttons [data-goto-t]
      var tbtn = t.closest("[data-goto-t]");
      if (tbtn) {
        ev.preventDefault();
        ev.stopPropagation();
        var tv = parseFloat(tbtn.getAttribute("data-goto-t"));
        if (isFinite(tv)) goToTime(tv);
        return;
      }

      // 5. Diagram zoom buttons / canvases
      var dz = t.closest("[data-diagram-zoom], [data-diagram-open]");
      if (dz) {
        ev.preventDefault();
        var did = dz.getAttribute("data-diagram-zoom") || dz.getAttribute("data-diagram-open");
        openDiagramLightbox(did);
        return;
      }

      // 6. Slide open buttons / figures
      var sOpen = t.closest("[data-slide-open]");
      if (sOpen) {
        ev.preventDefault();
        var sid = parseInt(sOpen.getAttribute("data-slide-open"), 10);
        if (sid) openSlideLightbox(sid);
        return;
      }

      // 7. Lightbox controls
      if (t.closest("#lb-close")) { ev.preventDefault(); closeLightbox(); return; }
      if (t.closest("#lb-prev")) { ev.preventDefault(); stepSlide(-1); return; }
      if (t.closest("#lb-next")) { ev.preventDefault(); stepSlide(1); return; }
      if (t.closest("#lb-fit")) { ev.preventDefault(); toggleFit(); return; }
      var lbBg = $("#lightbox");
      if (lbBg && t === lbBg) { closeLightbox(); return; }

      // 8. Docking practice widgets
      var dw = t.closest("[data-dock-widget]");
      if (dw) {
        ev.preventDefault();
        dockWidget(dw.getAttribute("data-dock-widget"));
        return;
      }
      if (t.closest("[data-restore-widgets]")) {
        ev.preventDefault();
        restoreAllWidgets();
        showToast("Все калькуляторы вернулись в свои главы!");
        return;
      }

      // 9. Mark chapter read
      var rb = t.closest("[data-read-ch]");
      if (rb) {
        ev.preventDefault();
        toggleRead(parseInt(rb.getAttribute("data-read-ch"), 10));
        return;
      }
      var sq = t.closest("[data-scroll-quiz]");
      if (sq) {
        ev.preventDefault();
        var sn = parseInt(sq.getAttribute("data-scroll-quiz"), 10);
        openChapter(sn, true);
        var qz = document.getElementById("quiz-ch-" + sn);
        if (qz) {
          setTimeout(function () {
            try { qz.scrollIntoView({ behavior: "instant", block: "start" }); } catch (e) { qz.scrollIntoView(); }
          }, 20);
        }
        return;
      }

      // 10. Buttons with data-goto-ch / data-nav (non-anchor buttons)
      var gc = t.closest("button[data-goto-ch]");
      if (gc) {
        ev.preventDefault();
        openChapter(parseInt(gc.getAttribute("data-goto-ch"), 10), true);
        return;
      }
      var bNav = t.closest("button[data-nav]");
      if (bNav) {
        ev.preventDefault();
        openView(bNav.getAttribute("data-nav"), true);
        return;
      }

      // 11. Sidebar or other anchor links with href="#/..."
      var aNav = t.closest('a[href^="#/"]');
      if (aNav) {
        ev.preventDefault();
        var href = aNav.getAttribute("href");
        if (href.indexOf("#/ch/") === 0) openChapter(parseInt(href.replace("#/ch/", ""), 10) || 1, true);
        else openView(href.replace("#/", ""), true);
        return;
      }

      // 12. In-page anchor links (TOC, #id links)
      var aIn = t.closest('a[data-inpage], a[href^="#"]:not([href^="#/"])');
      if (aIn) {
        ev.preventDefault();
        var id = aIn.getAttribute("data-inpage") || aIn.getAttribute("href").slice(1);
        var target = id ? document.getElementById(id) : null;
        if (target) {
          try { target.scrollIntoView({ behavior: "instant", block: "start" }); } catch (e) { target.scrollIntoView(); }
        }
        return;
      }

      // 13. Gallery / glossary filter pills
      var sp = t.closest("[data-slide-mod]");
      if (sp) {
        var mv = sp.getAttribute("data-slide-mod");
        state.slideFilter = (mv === "*" ? "*" : Number(mv));
        $$("#slides-pills .pill").forEach(function (p) { p.classList.toggle("active", p === sp); });
        filterSlides();
        return;
      }
      var gp = t.closest("[data-gcat]");
      if (gp) {
        state.glossCat = gp.getAttribute("data-gcat");
        $$("#gloss-pills .pill").forEach(function (p) { p.classList.toggle("active", p === gp); });
        filterGlossary();
        return;
      }

      // 14. Transcript rows click -> set study position to that exact row
      var tr = t.closest(".tr-row[data-t]");
      if (tr) {
        ev.preventDefault();
        var rt = parseFloat(tr.getAttribute("data-t"));
        if (isFinite(rt)) {
          var info = nearestRow(rt);
          var exact = info ? Number(info.row[0]) : rt;
          state.studyT = exact;
          if (curHighlightedRow) curHighlightedRow.classList.remove("current");
          tr.classList.add("current");
          curHighlightedRow = tr;
          updateStudyUI();
          // re-pin highlight to clicked row
          tr.classList.add("current");
          curHighlightedRow = tr;
          var subT = $("#sub-overlay-text");
          if (subT) subT.textContent = (info ? info.row[2] : "");
        }
        return;
      }

      // 15. Seek deltas buttons (-10s, +10s)
      var sd = t.closest("[data-seek-delta]");
      if (sd) {
        ev.preventDefault();
        var delta = parseFloat(sd.getAttribute("data-seek-delta")) || 0;
        state.studyT = Math.max(startBoundSafe(), Math.min(endBoundSafe(), state.studyT + delta));
        highlightExactRow(state.studyT, true);
        return;
      }
    });

    // Keyboard shortcuts
    document.addEventListener("keydown", function (ev) {
      if (ev.key === "Escape") {
        closeLightbox();
        closeMobileSidebar();
      } else if (state.lbMode === "slide" && $("#lightbox") && $("#lightbox").classList.contains("open")) {
        if (ev.key === "ArrowRight") { ev.preventDefault(); stepSlide(1); }
        if (ev.key === "ArrowLeft") { ev.preventDefault(); stepSlide(-1); }
      }
    });

    // Hashchange (browser back/forward or direct hash links)
    window.addEventListener("hashchange", function () {
      var h = String(window.location.hash || "");
      if (h.indexOf("#/") === 0) routeFromHash();
    });

    // Static control bindings
    var themeBtn = $("#theme-toggle");
    if (themeBtn) themeBtn.addEventListener("click", function () {
      state.theme = state.theme === "dark" ? "light" : "dark";
      lsSet("fpga_theme", state.theme);
      applyTheme();
    });

    var menuBtn = $("#menu-toggle");
    if (menuBtn) menuBtn.addEventListener("click", function () {
      var sb = $("#sidebar"), sc = $("#sb-scrim");
      if (sb) sb.classList.toggle("open");
      if (sc) sc.classList.toggle("show", sb ? sb.classList.contains("open") : false);
    });
    var scrim = $("#sb-scrim");
    if (scrim) scrim.addEventListener("click", closeMobileSidebar);

    var sSearch = $("#slides-search");
    if (sSearch) sSearch.addEventListener("input", filterSlides);
    var gSearch = $("#gloss-search");
    if (gSearch) gSearch.addEventListener("input", filterGlossary);
    var tSearch = $("#tr-search");
    if (tSearch) tSearch.addEventListener("input", filterTranscript);
    var tClear = $("#tr-clear");
    if (tClear) tClear.addEventListener("click", function () {
      if (tSearch) tSearch.value = "";
      filterTranscript();
    });

    // Drive video iframe ONLY on explicit click!
    var loadDriveBtn = $("#load-drive-btn");
    if (loadDriveBtn) loadDriveBtn.addEventListener("click", function () {
      loadDriveIframe();
    });

    // Local video file input
    var lvInput = $("#local-video-file");
    if (lvInput) lvInput.addEventListener("change", function () {
      if (lvInput.files && lvInput.files.length) mountLocalVideoFile(lvInput.files[0]);
    });

    var studyPlay = $("#study-play");
    if (studyPlay) studyPlay.addEventListener("click", function () {
      state.studyPlaying = !state.studyPlaying;
      updateStudyBtn();
      // If a local <video> exists, also toggle it? Keep study marker independent for predictability; sync local video via slider.
    });
    var sSlider = $("#study-slider");
    if (sSlider) sSlider.addEventListener("input", function () {
      state.studyT = parseFloat(sSlider.value) || startBoundSafe();
      var v = $("#local-video-el");
      if (v && v.tagName === "VIDEO") { try { v.currentTime = state.studyT; } catch (e) { /* ignore */ } }
      highlightExactRow(state.studyT, false);
      updateStudyUI();
    });

    var jumpBtn = $("#jump-time-btn");
    if (jumpBtn) jumpBtn.addEventListener("click", doTimeJumpFromInput);
    var jInput = $("#jump-time-input");
    if (jInput) jInput.addEventListener("keydown", function (e) {
      if (e.key === "Enter") { e.preventDefault(); doTimeJumpFromInput(); }
    });

    var subToggle = $("#sub-toggle");
    if (subToggle) subToggle.addEventListener("click", function () {
      state.subOverlayOn = !state.subOverlayOn;
      updateStudyUI();
      subToggle.textContent = state.subOverlayOn ? "Субтитры на экране: вкл" : "Субтитры на экране: выкл";
    });

    var loopBtn = $("#loop-btn");
    if (loopBtn) loopBtn.addEventListener("click", function () {
      state.loopOn = !state.loopOn;
      if (state.loopOn) {
        state.loopA = Math.max(startBoundSafe(), state.studyT - 10);
        state.loopB = Math.min(endBoundSafe(), state.studyT + 10);
        loopBtn.textContent = "Повтор фрагмента ±10 с: ВКЛ";
        loopBtn.classList.add("is-done");
      } else {
        loopBtn.textContent = "Повтор фрагмента ±10 с: выкл";
        loopBtn.classList.remove("is-done");
      }
    });

    startStudyTimer();
  }

  function loadDriveIframe() {
    var wrap = $("#video-stage-box");
    if (!wrap) return;
    var existing = $("#drive-iframe");
    if (existing) {
      showToast("Плеер Google Drive уже загружен в окне.");
      return;
    }
    var ph = $("#video-placeholder");
    if (ph) ph.style.display = "none";
    var vId = CMETA.driveVideoId || "1AKQ5iNASyLy61yDQMDH45LApXmS4dAgC";
    var ifr = document.createElement("iframe");
    ifr.id = "drive-iframe";
    ifr.setAttribute("title", "Видео лекции на Google Drive (загружено по клику пользователя)");
    ifr.setAttribute("allow", "autoplay; fullscreen");
    ifr.setAttribute("allowfullscreen", "");
    ifr.src = "https://drive.google.com/file/d/" + vId + "/preview";
    wrap.insertBefore(ifr, wrap.firstChild);
    showToast("Встроенное видео Google Drive загружается в окне (только по вашему клику). Если сеть закрыта — используйте кнопку «Открыть свой локальный видеофайл…».");
  }

  function doTimeJumpFromInput() {
    var inp = $("#jump-time-input");
    if (!inp) return;
    var raw = String(inp.value || "").trim();
    if (!raw) return;
    var sec = 0;
    if (raw.indexOf(":") >= 0) {
      var parts = raw.split(":").map(function (p) { return parseFloat(p) || 0; });
      if (parts.length === 3) sec = parts[0] * 3600 + parts[1] * 60 + parts[2];
      else if (parts.length === 2) sec = parts[0] * 60 + parts[1];
      else sec = parts[0];
    } else {
      sec = parseFloat(raw) || 0;
    }
    // If user enters classroom wall-clock like 18:30? Only parse time within SRT range [firstSec, lastSec]
    if (sec < startBoundSafe()) {
      // maybe user typed MM:SS of lecture? clamp gently and explain
      sec = Math.max(startBoundSafe(), sec);
    }
    sec = Math.min(endBoundSafe(), sec);
    goToTime(sec);
  }

  /* ---------------- Init all synchronously ---------------- */
  function initApp() {
    applyTheme();
    buildChaptersDOM();
    buildHomeCards();
    buildSlidesGallery();
    buildGlossary();

    var prRoot = $("#practice-root");
    if (prRoot && window.PRACTICE_HTML) prRoot.innerHTML = window.PRACTICE_HTML;

    buildTranscriptDOM();
    updateDockNote();

    // Render all study SVG diagrams inside their .diagram-canvas[data-diagram] containers (from diagrams.js)
    $$(".diagram-canvas[data-diagram]").forEach(function (dc) {
      var did = dc.getAttribute("data-diagram");
      if (did && DIAGRAMS[did] && dc.getAttribute("data-d-mounted") !== "1") {
        dc.innerHTML = uniquifySvgIds(DIAGRAMS[did], 'diag' + (svgMountCounter++));
        dc.setAttribute("data-d-mounted", "1");
      }
    });

    // Mount all 8 widgets once (each in its .w-mount[data-widget])
    if (typeof window.mountWidgets === "function") {
      window.mountWidgets(document);
    }

    bindEvents();

    // Initial route (default home)
    var h0 = String(window.location.hash || "");
    if (h0.indexOf("#/") === 0) routeFromHash();
    else openView("home", false);

    // Small debugging/automation hooks (no network):
    window.openChapter = function (n) { openChapter(n, true); };
    window.openView = function (v) { openView(v, true); };
    window.openSlideLightbox = openSlideLightbox;
    window.closeLightbox = closeLightbox;
    window.openDiagramLightbox = openDiagramLightbox;
    window.appState = state;
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initApp);
  } else {
    initApp();
  }
})();
