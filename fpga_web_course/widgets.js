/* Interactive widgets for FPGA Power Supply Web Course (offline, vanilla JS).
 * All 8 widgets are mounted idempotently via window.mountWidgets(root):
 * - each .w-mount[data-widget] carries data-w-mounted="1" after mounting, so repeat calls never duplicate UI or listeners;
 * - all selectors are scoped inside the mount element (no global id lookups, no id attributes generated inside widgets);
 * - each mount owns its own state in its factory closure and cleans up its animation frames only via its own scope.
 */
(function () {
  "use strict";

  function fmt(v, dec) {
    if (!isFinite(v)) return "—";
    return String(parseFloat(v.toFixed(dec)));
  }
  function fx(v, dec) {
    if (!isFinite(v)) return "—";
    return v.toFixed(dec);
  }
  function esc(s) {
    return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  }
  function escQ(s) {
    return esc(s).replace(/"/g, "&quot;");
  }
  function setHTML(elm, html) {
    if (elm) elm.innerHTML = html;
  }
  function setText(elm, txt) {
    if (elm) elm.textContent = txt;
  }
  function setStatus(box, kind, text) {
    const st = box.querySelector('[data-role="status"]');
    if (st) {
      st.className = "w-status " + kind;
      st.setAttribute("data-state", kind);
      st.innerHTML = text;
    }
  }

  /* Helper: build a range control row with label and live readout */
  function rangeRow(field, label, min, max, step, value, unit) {
    return (
      '<div class="w-ctrl"><label for=""><span>' + esc(label) + '</span><span class="mono" data-val-for="' + field + '">' +
      esc(fmt(value, 3) + (unit ? " " + unit : "")) + "</span></label>" +
      '<input type="range" data-field="' + field + '" aria-label="' + escQ(label) + '" min="' + min + '" max="' + max + '" step="' + step + '" value="' + value + '">' +
      "</div>"
    );
  }

  function bindFields(box, onChange) {
    box.querySelectorAll("[data-field]").forEach(function (inp) {
      inp.addEventListener("input", onChange);
      inp.addEventListener("change", onChange);
    });
  }

  /* ===================================================================
   * 1. powertree (Chapter 3): 12 V -> DC/DC -> 5 V -> LDO (5 -> 2.5 V) + other 5V loads
   * =================================================================== */
  function mountPowerTree(mount) {
    mount.innerHTML =
      '<div class="w-controls">' +
      rangeRow("iLdo", "Ток нагрузки на выходе LDO 2,5 В", 0, 4, 0.05, 1.2, "А") +
      rangeRow("iOther", "Ток прочих потребителей шины 5 В", 0, 5, 0.1, 2.0, "А") +
      rangeRow("effDc", "Учебный КПД DC/DC 12 В → 5 В", 50, 98, 1, 90, "%") +
      "</div>" +
      '<div class="mathbox" style="text-align:left"><div class="math-main" style="font-size:13.5px">Модель закона Ома: P_тепло(LDO) = (5 − 2,5)·I_LDO = 2,5·I_LDO [Вт]; доля от 3 А = I_LDO/3·100 %</div>' +
      '<div class="math-note">Полный ток шины 5 В: I₅ = I_прочие + I_LDO. Мощность на выходе DC/DC P₅ = 5·I₅, потребляемая из 12 В P₁₂ = P₅ / (η_DC/100), ток из шины 12 В I₁₂ = P₁₂ / 12.</div></div>' +
      '<div class="w-metrics">' +
      '<div class="w-met"><div class="m-val" data-out="share">—</div><div class="m-lbl">Доля тока LDO от учебных 3 А (%)</div></div>' +
      '<div class="w-met"><div class="m-val" data-out="pLdo">—</div><div class="m-lbl">Нагрев LDO P = (5−2,5)·I (Вт)</div></div>' +
      '<div class="w-met"><div class="m-val" data-out="i5">—</div><div class="m-lbl">Ток на шине 5 В (А)</div></div>' +
      '<div class="w-met"><div class="m-val" data-out="i12">—</div><div class="m-lbl">Ток, берущийся из шины 12 В (А)</div></div>' +
      '<div class="w-met"><div class="m-val" data-out="p12">—</div><div class="m-lbl">Мощность, взятая из 12 В (Вт)</div></div>' +
      "</div>" +
      '<div class="w-svg-wrap" data-role="svg"></div>' +
      '<div class="w-status ok" data-role="status"></div>';

    function num(f) {
      const inp = mount.querySelector('input[data-field="' + f + '"]');
      return inp ? (parseFloat(inp.value) || 0) : 0;
    }
    function out(k) { return mount.querySelector('[data-out="' + k + '"]'); }

    function update() {
      const iLdo = num("iLdo"), iOther = num("iOther"), eff = num("effDc");
      const share = (iLdo / 3) * 100;
      const pLdo = (5 - 2.5) * iLdo;
      const i5 = iOther + iLdo;
      const p5 = 5 * i5;
      const p12 = p5 / (eff / 100);
      const i12 = p12 / 12;
      const pHeatDc = p12 - p5;

      setText(mount.querySelector('[data-val-for="iLdo"]'), fmt(iLdo, 2) + " А");
      setText(mount.querySelector('[data-val-for="iOther"]'), fmt(iOther, 2) + " А");
      setText(mount.querySelector('[data-val-for="effDc"]'), fmt(eff, 0) + " %");
      setText(out("share"), fmt(share, 1) + " %");
      setText(out("pLdo"), fmt(pLdo, 3) + " Вт");
      setText(out("i5"), fmt(i5, 3) + " А");
      setText(out("i12"), fmt(i12, 3) + " А");
      setText(out("p12"), fmt(p12, 2) + " Вт");

      const svg =
        '<svg viewBox="0 0 880 330" style="width:100%;height:auto;display:block;background:#f8fafc" role="img" aria-label="Дерево питания 12В через DC/DC к 5В и LDO 2.5В">' +
        '<defs><marker id="arr-pt-local" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 Z" fill="#1d4ed8"/></marker></defs>' +
        '<rect x="20" y="125" width="120" height="70" rx="10" fill="#1e3a8a"/>' +
        '<text x="80" y="153" text-anchor="middle" fill="#fff" font-size="16" font-weight="700">Шина 12 В</text>' +
        '<text x="80" y="176" text-anchor="middle" fill="#dbeafe" font-size="12">Магистраль</text>' +
        '<line x1="140" y1="160" x2="245" y2="160" stroke="#1d4ed8" stroke-width="3"/>' +
        '<text x="192" y="143" text-anchor="middle" fill="#1e3a8a" font-size="13" font-weight="700">I₁₂ = ' + fmt(i12, 3) + ' А</text>' +
        '<text x="192" y="182" text-anchor="middle" fill="#334155" font-size="12">P₁₂ = ' + fmt(p12, 2) + ' Вт</text>' +
        '<rect x="245" y="115" width="175" height="90" rx="12" fill="#eff6ff" stroke="#1d4ed8" stroke-width="2"/>' +
        '<text x="332" y="142" text-anchor="middle" fill="#1e3a8a" font-size="14" font-weight="700">Импульсный DC/DC</text>' +
        '<text x="332" y="164" text-anchor="middle" fill="#0f172a" font-size="13">12 В → 5 В</text>' +
        '<text x="332" y="186" text-anchor="middle" fill="#475569" font-size="12">КПД модели η = ' + fmt(eff, 0) + ' %</text>' +
        '<line x1="420" y1="160" x2="505" y2="160" stroke="#ea580c" stroke-width="3"/>' +
        '<text x="462" y="143" text-anchor="middle" fill="#9a3412" font-size="13" font-weight="700">I₅ = ' + fmt(i5, 2) + ' А</text>' +
        '<line x1="505" y1="65" x2="505" y2="255" stroke="#ea580c" stroke-width="4"/>' +
        '<text x="515" y="45" fill="#9a3412" font-size="14" font-weight="700">Шина 5 В (P₅ = ' + fmt(p5, 2) + ' Вт)</text>' +
        '<line x1="505" y1="80" x2="585" y2="80" stroke="#ea580c" stroke-width="2.5"/>' +
        '<rect x="585" y="45" width="265" height="70" rx="10" fill="#fff7ed" stroke="#ea580c" stroke-width="1.6"/>' +
        '<text x="717" y="72" text-anchor="middle" fill="#7c2d12" font-size="13" font-weight="700">Прочие потребители на 5 В</text>' +
        '<text x="717" y="96" text-anchor="middle" fill="#7c2d12" font-size="14" font-weight="700">I_проч = ' + fmt(iOther, 2) + ' А</text>' +
        '<line x1="505" y1="235" x2="585" y2="235" stroke="#ea580c" stroke-width="2.5"/>' +
        '<rect x="585" y="195" width="135" height="80" rx="10" fill="#ecfeff" stroke="#0f766e" stroke-width="2"/>' +
        '<text x="652" y="220" text-anchor="middle" fill="#0f766e" font-size="14" font-weight="700">LDO</text>' +
        '<text x="652" y="241" text-anchor="middle" fill="#134e4a" font-size="12">5 → 2,5 В</text>' +
        '<text x="652" y="262" text-anchor="middle" fill="#b91c1c" font-size="11.5">Тепло: ' + fmt(pLdo, 2) + ' Вт</text>' +
        '<line x1="720" y1="235" x2="772" y2="235" stroke="#0f766e" stroke-width="2.5"/>' +
        '<text x="795" y="225" text-anchor="middle" fill="#0f766e" font-size="14" font-weight="700">2,5 В</text>' +
        '<text x="795" y="246" text-anchor="middle" fill="#0f172a" font-size="12.5" font-weight="700">' + fmt(iLdo, 2) + ' А</text>' +
        '<text x="795" y="264" text-anchor="middle" fill="#475569" font-size="11">' + fmt(share, 1) + '% от 3 А</text>' +
        '<text x="440" y="316" text-anchor="middle" fill="#64748b" font-size="11.5">Учебная модель связок дерева питания по JPG 15 — закон Ома и баланс мощности (не паспортная таблица конкретной микросхемы)</text>' +
        "</svg>";
      setHTML(mount.querySelector('[data-role="svg"]'), svg);

      if (iLdo > 3 + 1e-9) {
        setStatus(mount, "bad", "Внимание: Ток нагрузки LDO <b>I = " + fmt(iLdo, 2) + " А</b> превышает учебный паспортный ориентир <b>3 А</b> для этого плеча! Доля от 3 А = " + fmt(share, 1) + " %, нагрев LDO вырос до " + fmt(pLdo, 2) + " Вт.");
      } else {
        setStatus(mount, "ok", "OK: Режим в рамках учебного плеча (I_LDO = " + fmt(iLdo, 2) + " А — это <b>" + fmt(share, 1) + " %</b> от 3 А). Нагрев LDO: <b>" + fmt(pLdo, 2) + " Вт</b>; из шины 12 В через DC/DC (η = " + fmt(eff, 0) + " %, потери самого DC/DC ≈ " + fmt(pHeatDc, 2) + " Вт) подтягивается ток <b>I₁₂ = " + fmt(i12, 3) + " А</b> (" + fmt(p12, 2) + " Вт).");
      }
    }
    bindFields(mount, update);
    update();
  }

  /* ===================================================================
   * 2. ldo (Chapter 4): P = (Vin − Vout)·Iout + Vin·Iq, eta with Iq, Tj = Ta + P*Rth, threshold 125 °C
   * =================================================================== */
  function mountLdo(mount) {
    mount.innerHTML =
      '<div class="w-controls">' +
      rangeRow("vin", "Входное напряжение Vin", 2, 16, 0.1, 5.0, "В") +
      rangeRow("vout", "Выходное напряжение Vout", 1, 12, 0.1, 3.3, "В") +
      rangeRow("iout", "Ток нагрузки Iout", 0.05, 3, 0.05, 1.0, "А") +
      rangeRow("ta", "Температура окружения Ta", -20, 85, 1, 25, "°C") +
      rangeRow("rth", "Тепловое сопротивление RθJA", 10, 150, 5, 35, "°C/Вт") +
      rangeRow("iq", "Ток покоя Iq (в мкА!)", 1, 5000, 1, 100, "мкА") +
      rangeRow("effDc", "КПД сравниваемого импульсного DC/DC", 50, 97, 1, 85, "%") +
      "</div>" +
      '<div class="mathbox" style="text-align:left"><div class="math-main" style="font-size:13.5px">P_тепла = (Vin − Vout)·Iout + Vin·Iq  [Вт]   (Iq в формуле — в Амперах: Iq_мкА·10⁻⁶)</div>' +
      '<div class="math-note">КПД с учётом Iq: η = P_нагрузки / P_из_источника = (Vout·Iout) / [Vin·(Iout + Iq)] · 100 %. Температура кристалла: Tj = Ta + P_тепла·RθJA; учебный предел модели — 125 °C.</div></div>' +
      '<div class="w-metrics">' +
      '<div class="w-met"><div class="m-val" data-out="pLdo">—</div><div class="m-lbl">Тепло LDO P (Вт)</div></div>' +
      '<div class="w-met"><div class="m-val" data-out="eff">—</div><div class="m-lbl">КПД LDO с учётом Iq (%)</div></div>' +
      '<div class="w-met"><div class="m-val" data-out="tj">—</div><div class="m-lbl">Температура кристалла Tj (°C)</div></div>' +
      '<div class="w-met"><div class="m-val" data-out="pDc">—</div><div class="m-lbl">Тепло у DC/DC при η слайдера (Вт)</div></div>' +
      '<div class="w-met"><div class="m-val" data-out="iqW">—</div><div class="m-lbl">Добавка потерь на Iq Vin·Iq (Вт)</div></div>' +
      "</div>" +
      '<div class="w-svg-wrap" data-role="svg"></div>' +
      '<div class="w-status ok" data-role="status"></div>';

    function num(f) {
      const inp = mount.querySelector('input[data-field="' + f + '"]');
      return inp ? (parseFloat(inp.value) || 0) : 0;
    }
    function out(k) { return mount.querySelector('[data-out="' + k + '"]'); }

    function update() {
      const vin = num("vin"), vout = num("vout"), iout = num("iout"), ta = num("ta"), rth = num("rth"), iqU = num("iq"), effDc = num("effDc");
      const iqA = iqU * 1e-6;
      const pCond = (vin - vout) * iout;
      const pIq = vin * iqA;
      const pHeat = pCond + pIq;
      const pOut = vout * iout;
      const pIn = vin * (iout + iqA);
      const eta = pIn > 0 ? (pOut / pIn) * 100 : 0;
      const tj = ta + pHeat * rth;
      const pOutForDc = Math.max(0, pOut);
      const pHeatDc = pOutForDc * (100 / effDc - 1);

      setText(mount.querySelector('[data-val-for="vin"]'), fmt(vin, 1) + " В");
      setText(mount.querySelector('[data-val-for="vout"]'), fmt(vout, 1) + " В");
      setText(mount.querySelector('[data-val-for="iout"]'), fmt(iout, 2) + " А");
      setText(mount.querySelector('[data-val-for="ta"]'), fmt(ta, 0) + " °C");
      setText(mount.querySelector('[data-val-for="rth"]'), fmt(rth, 0) + " °C/Вт");
      setText(mount.querySelector('[data-val-for="iq"]'), fmt(iqU, 0) + " мкА");
      setText(mount.querySelector('[data-val-for="effDc"]'), fmt(effDc, 0) + " %");

      setText(out("pLdo"), fmt(pHeat, 4) + " Вт");
      setText(out("eff"), fmt(eta, 2) + " %");
      setText(out("tj"), fmt(tj, 1) + " °C");
      setText(out("pDc"), fmt(pHeatDc, 3) + " Вт");
      setText(out("iqW"), fmt(pIq, 5) + " Вт");

      const bars = [
        { lbl: "LDO P = (Vin−Vout)·I + Vin·Iq", val: Math.max(0, pHeat), col: "#1d4ed8" },
        { lbl: "Импульсный DC/DC при η = " + fmt(effDc, 0) + "%", val: pHeatDc, col: "#ea580c" }
      ];
      const maxV = Math.max(0.5, bars[0].val, bars[1].val) * 1.2;
      const bw = Math.min(600, (bars[0].val / maxV) * 600);
      const dw = Math.min(600, (bars[1].val / maxV) * 600);
      const svg =
        '<svg viewBox="0 0 880 200" style="width:100%;height:auto;display:block;background:#f8fafc" role="img" aria-label="Сравнение тепла LDO и импульсного DC-DC">' +
        '<text x="20" y="34" fill="#0f172a" font-size="13.5" font-weight="700">LDO (5→Vout): P_тепла = ' + fmt(pHeat, 3) + ' Вт, Tj = ' + fmt(tj, 1) + ' °C</text>' +
        '<rect x="20" y="46" width="' + bw + '" height="28" rx="6" fill="#1d4ed8"/>' +
        '<text x="25" y="102" fill="#0f172a" font-size="13.5" font-weight="700">Импульсный DC/DC при η = ' + fmt(effDc, 0) + '%: его тепло ≈ ' + fmt(pHeatDc, 3) + ' Вт</text>' +
        '<rect x="20" y="114" width="' + dw + '" height="28" rx="6" fill="#ea580c"/>' +
        '<line x1="20" y1="158" x2="860" y2="158" stroke="#cbd5e1" stroke-width="1"/>' +
        '<text x="20" y="182" fill="#475569" font-size="12">Полная мощность из источника Vin·(Iout+Iq) = ' + fmt(pIn, 4) + ' Вт; на нагрузку уходит P_вых = Vout·Iout = ' + fmt(pOut, 3) + ' Вт; разность = тепло!</text>' +
        "</svg>";
      setHTML(mount.querySelector('[data-role="svg"]'), svg);

      if (tj > 125 + 1e-6) {
        setStatus(mount, "bad", "Перегрев: Перегрев модели! Температура кристалла <b>Tj = " + fmt(tj, 1) + " °C</b> превышает учебный предел модели <b>125 °C</b> (Ta = " + fmt(ta, 0) + " °C + P·RθJA = " + fmt(pHeat, 3) + " Вт × " + fmt(rth, 0) + " °C/Вт). Это предупреждение нашей учебной модели с порогом 125 °C, а не единый паспорт всех микросхем мира.");
      } else if (vin < vout - 1e-6) {
        setStatus(mount, "warn", "Внимание: Вход Vin = " + fmt(vin, 2) + " В ниже выхода Vout = " + fmt(vout, 2) + " В — LDO не может поднять напряжение до Vout; проверьте также Dropout в Главе 7 (учебный ориентир 0,3 В).");
      } else {
        setStatus(mount, "ok", "OK: Тепло LDO: <b>" + fmt(pHeat, 3) + " Вт</b> (из них (Vin−Vout)·Iout = " + fmt(pCond, 3) + " Вт и Vin·Iq = " + fmt(pIq, 5) + " Вт), КПД с учётом Iq = <b>" + fmt(eta, 2) + " %</b>. Температура кристалла <b>Tj = " + fmt(tj, 1) + " °C</b> &lt; 125 °C.");
      }
    }
    bindFields(mount, update);
    update();
  }

  /* ===================================================================
   * 3. buck (Chapter 6): CCM model D = Vout/Vin, dIL, IL_peak vs I_sat, ripple mV with ESR
   * =================================================================== */
  function mountBuck(mount) {
    mount.innerHTML =
      '<div class="w-controls">' +
      rangeRow("vin", "Входное напряжение Vin", 5, 30, 0.5, 12, "В") +
      rangeRow("vout", "Выходное напряжение Vout", 1, 12, 0.1, 3.3, "В") +
      rangeRow("fsw", "Частота переключения fsw (ВНИМАНИЕ: единица ползунка — кГц!)", 100, 2000, 50, 500, "кГц") +
      rangeRow("l", "Индуктивность дросселя L", 1, 100, 1, 10, "мкГн") +
      rangeRow("iout", "Средний ток нагрузки Iout", 0.1, 8, 0.05, 2.0, "А") +
      rangeRow("c", "Ёмкость выходного конденсатора C", 10, 470, 5, 100, "мкФ") +
      rangeRow("esr", "Эквивалентное последовательное сопротивление ESR", 0, 0.2, 0.005, 0.05, "Ом") +
      rangeRow("isat", "Предел насыщения катушки I_sat", 0.5, 8, 0.1, 3.0, "А") +
      "</div>" +
      '<div class="mathbox" style="text-align:left"><div class="math-main" style="font-size:13px">D = Vout / Vin;   ΔIL = Vout·(1 − D) / (L·fsw)   (L в Гн, fsw в Гц!);   IL_peak = Iout + ΔIL/2</div>' +
      '<div class="math-note">Учебная модель CCM: I_ср катушки = Iout; если Iout &lt; ΔIL/2 — пила достигает нуля (режим прерывистого тока DCM, в описании «CCM/BCD»). Пульсации напряжения: ΔV_C = ΔIL/(8·C·fsw), ΔV_ESR = ΔIL·ESR, в мВ умножаем на 1000.</div></div>' +
      '<div class="w-metrics">' +
      '<div class="w-met"><div class="m-val" data-out="d">—</div><div class="m-lbl">Коэффициент заполнения D = Vout/Vin</div></div>' +
      '<div class="w-met"><div class="m-val" data-out="dil">—</div><div class="m-lbl">Размах тока катушки ΔIL (А)</div></div>' +
      '<div class="w-met"><div class="m-val" data-out="ilpeak">—</div><div class="m-lbl">Пиковый ток IL_peak (А)</div></div>' +
      '<div class="w-met"><div class="m-val" data-out="dv">—</div><div class="m-lbl">Пульсации выхода суммарно (мВ)</div></div>' +
      '<div class="w-met"><div class="m-val" data-out="mode">—</div><div class="m-lbl">Режим проводимости (CCM или DCM)</div></div>' +
      "</div>" +
      '<p class="small muted" style="margin:4px 0 0" data-role="subbreak"></p>' +
      '<div class="w-svg-wrap" data-role="svg"></div>' +
      '<div class="w-status ok" data-role="status"></div>';

    function num(f) {
      const inp = mount.querySelector('input[data-field="' + f + '"]');
      return inp ? (parseFloat(inp.value) || 0) : 0;
    }
    function out(k) { return mount.querySelector('[data-out="' + k + '"]'); }

    function update() {
      const vin = num("vin"), vout = num("vout"), fKHz = num("fsw"), lUH = num("l"), iout = num("iout"), cUF = num("c"), esr = num("esr"), isat = num("isat");
      const fHz = fKHz * 1000;
      const L = lUH * 1e-6;
      const C = cUF * 1e-6;
      const D = vin > 0 ? vout / vin : 0;
      const dIL = (L > 0 && fHz > 0) ? (vout * (1 - D)) / (L * fHz) : 0;
      const iAvg = iout;
      const iMin = iout - dIL / 2;
      const iPeak = iout + dIL / 2;
      const dvCap = (fHz > 0 && C > 0) ? (dIL / (8 * C * fHz)) * 1000 : 0;
      const dvEsr = dIL * esr * 1000;
      const dvSum = dvCap + dvEsr;
      const inCCM = iout >= dIL / 2 - 1e-9 && D < 1;

      setText(mount.querySelector('[data-val-for="vin"]'), fmt(vin, 1) + " В");
      setText(mount.querySelector('[data-val-for="vout"]'), fmt(vout, 1) + " В");
      setText(mount.querySelector('[data-val-for="fsw"]'), fmt(fKHz, 0) + " кГц (= " + fmt(fHz / 1e6, 2) + " МГц)");
      setText(mount.querySelector('[data-val-for="l"]'), fmt(lUH, 1) + " мкГн");
      setText(mount.querySelector('[data-val-for="iout"]'), fmt(iout, 2) + " А");
      setText(mount.querySelector('[data-val-for="c"]'), fmt(cUF, 0) + " мкФ");
      setText(mount.querySelector('[data-val-for="esr"]'), fmt(esr, 3) + " Ом");
      setText(mount.querySelector('[data-val-for="isat"]'), fmt(isat, 1) + " А");

      setText(out("d"), fmt(D, 3) + (D >= 0 && D <= 1 ? " (" + fmt(D * 100, 1) + " %)" : ""));
      setText(out("dil"), fmt(dIL, 3) + " А");
      setText(out("ilpeak"), fmt(iPeak, 3) + " А");
      setText(out("dv"), fmt(dvSum, 2) + " мВ");
      setText(out("mode"), D >= 1 ? "Вне режима" : (inCCM ? "CCM" : "DCM"));
      setText(mount.querySelector('[data-role="subbreak"]'),
        "Разложение пульсаций: на ёмкости ΔV_C ≈ " + fmt(dvCap, 2) + " мВ, на ESR ΔV_ESR = ΔIL·ESR ≈ " + fmt(dvEsr, 2) + " мВ; минимум тока катушки I_min = Iout − ΔIL/2 = " + fmt(iMin, 3) + " А; период T = " + fmt(1000 / fKHz, 2) + " мкс.");

      // SVG sawtooth of inductor current over 3 switching periods
      const W = 840, H = 250, left = 62, top = 24, bot = 212;
      const spanT = 3; // 3 periods shown horizontally
      const maxI = Math.max(isat, iPeak, iAvg) * 1.25 + 0.1;
      function xAt(fracOfTotal) { return left + fracOfTotal * (W - left - 30); }
      function yAt(iVal) { return bot - (Math.max(-0.2, iVal) / maxI) * (bot - top); }
      let path = "";
      const ptsCount = 120;
      // Ideal triangular sawtooth in continuous model (and clip visually at 0 note for DCM context)
      for (let k = 0; k <= ptsCount; k++) {
        const u = (k / ptsCount) * spanT; // position in periods 0..3
        const frac = u - Math.floor(u);
        const val = iMin + dIL * frac;
        const px = xAt(u / spanT), py = yAt(val);
        path += (k === 0 ? "M" : "L") + px.toFixed(1) + "," + py.toFixed(1) + " ";
      }
      const yIsat = yAt(isat), yIavg = yAt(iAvg), yZero = yAt(0);
      const svg =
        '<svg viewBox="0 0 880 255" style="width:100%;height:auto;display:block;background:#f8fafc" role="img" aria-label="Пила тока катушки Buck">' +
        '<line x1="' + left + '" y1="' + top + '" x2="' + left + '" y2="' + bot + '" stroke="#475569" stroke-width="1.5"/>' +
        '<line x1="' + left + '" y1="' + bot + '" x2="' + (W - 20) + '" y2="' + bot + '" stroke="#475569" stroke-width="1.5"/>' +
        '<line x1="' + left + '" y1="' + yZero + '" x2="' + (W - 30) + '" y2="' + yZero + '" stroke="#94a3b8" stroke-dasharray="3,3" stroke-width="1"/>' +
        '<text x="' + (left - 8) + '" y="' + (yZero + 4) + '" text-anchor="end" fill="#475569" font-size="11">0 А</text>' +
        '<line x1="' + left + '" y1="' + yIavg + '" x2="' + (W - 30) + '" y2="' + yIavg + '" stroke="#16a34a" stroke-dasharray="6,4" stroke-width="1.5"/>' +
        '<text x="' + (left - 8) + '" y="' + (yIavg + 4) + '" text-anchor="end" fill="#15803d" font-size="11">Iout</text>' +
        '<line x1="' + left + '" y1="' + yIsat + '" x2="' + (W - 30) + '" y2="' + yIsat + '" stroke="#dc2626" stroke-width="2" stroke-dasharray="8,4"/>' +
        '<text x="' + (left - 8) + '" y="' + (yIsat + 4) + '" text-anchor="end" fill="#dc2626" font-size="11" font-weight="700">I_sat</text>' +
        '<path d="' + path + '" fill="none" stroke="#1d4ed8" stroke-width="3"/>' +
        '<text x="' + (left + 10) + '" y="' + (top + 12) + '" fill="#1d4ed8" font-size="12.5" font-weight="700">Пила i_L(t): пик IL_peak = ' + fmt(iPeak, 3) + ' А, ΔIL = ' + fmt(dIL, 3) + ' А (красный пунктир — предел насыщения I_sat = ' + fmt(isat, 2) + ' А)</text>' +
        '<text x="' + left + '" y="' + (bot + 24) + '" fill="#64748b" font-size="11.5">Показаны 3 периода переключения T (' + fmt(1000 / fKHz, 2) + " мкс" + ' каждый при fsw = ' + fmt(fKHz, 0) + ' кГц)</text>' +
        "</svg>";
      setHTML(mount.querySelector('[data-role="svg"]'), svg);

      if (D >= 1 - 1e-9 || D <= 0) {
        setStatus(mount, "bad", "Внимание: Невозможный режим понижения: Vout = " + fmt(vout, 2) + " В при Vin = " + fmt(vin, 2) + " В (D = Vout/Vin = " + fmt(D, 3) + " — должен быть в пределах (0, 1)).");
      } else if (iPeak > isat + 1e-9) {
        setStatus(mount, "bad", "Ошибка: Пиковый ток катушки <b>IL_peak = " + fmt(iPeak, 3) + " А</b> превышает заданный паспортный предел насыщения <b>I_sat = " + fmt(isat, 2) + " А</b>! При превышении насыщения индуктивность дросселя резко падает, и ток растёт непредсказуемо.");
      } else if (!inCCM) {
        setStatus(mount, "warn", "Преобразователь перешёл в <b>прерывистый ток (DCM)</b> — в описании главы указано «проверяет, не перешёл ли в прерывистый ток (CCM/BCD)». Ток нагрузки Iout = " + fmt(iout, 2) + " А меньше половины размаха пилы ΔIL/2 = " + fmt(dIL / 2, 3) + " А (I_min стал бы отрицательным — ток катушки падает до нуля в течение периода).");
      } else {
        setStatus(mount, "ok", "OK: Режим <b>непрерывного тока CCM</b>: пила i_L не касается нуля (I_min = " + fmt(iMin, 3) + " А &gt; 0). Пик IL_peak = <b>" + fmt(iPeak, 3) + " А</b> ниже предела I_sat = " + fmt(isat, 2) + " А; выходные пульсации в нашей модели — <b>" + fmt(dvSum, 2) + " мВ</b>.");
      }
    }
    bindFields(mount, update);
    update();
  }

  /* ===================================================================
   * 4. psrr (Chapter 7): curve model matching JPG 16 zones, K = 10^(PSRR/20), dropout 0.3 V
   * =================================================================== */
  const PSRR_POINTS = [
    [1.0, 72.0],                 // 10 Hz — ~70-73 dB zone
    [3.0, 72.0],                 // 1000 Hz — still ~72 dB at 10..1000 Hz
    [4.0, 52.0],                 // 10 kHz — slope down to 10 kHz
    [5.0, 30.0],                 // 100 kHz — decline continues
    [Math.log10(300000), 11.5],   // 300 kHz — dip region begins (~10-12 dB)
    [Math.log10(340000), 10.0],   // ~340 kHz — bottom ~10 dB
    [Math.log10(410000), 10.0],   // ~410 kHz — bottom stays ~10 dB in 300-450 kHz
    [Math.log10(450000), 11.0],   // 450 kHz — dip end (~10-11 dB)
    [6.0, 20.0]                  // 1 MHz — moderate rise toward 1 MHz
  ];

  function psrrAtFreq(fHz) {
    const lf = Math.log10(Math.max(1, fHz));
    if (lf <= PSRR_POINTS[0][0]) return PSRR_POINTS[0][1];
    for (let i = 1; i < PSRR_POINTS.length; i++) {
      const p1 = PSRR_POINTS[i];
      if (lf <= p1[0]) {
        const p0 = PSRR_POINTS[i - 1];
        const u = (lf - p0[0]) / (p1[0] - p0[0]);
        return p0[1] + (p1[1] - p0[1]) * u;
      }
    }
    return PSRR_POINTS[PSRR_POINTS.length - 1][1];
  }

  function mountPsrr(mount) {
    mount.innerHTML =
      '<div class="w-controls">' +
      '<div class="w-ctrl" style="grid-column:1 / -1"><label><span>Частота входной помехи f (логарифмический ползунок 10 Гц … 1 000 000 Гц)</span><span class="mono" data-val-for="freq">1 000 Гц</span></label>' +
      '<input type="range" data-field="freqPos" aria-label="Логарифмический ползунок частоты от 10 до 1000000 Гц" min="0" max="1000" step="1" value="400"></div>' +
      rangeRow("amp", "Амплитуда помехи на входе LDO", 1, 200, 1, 60, "мВ") +
      rangeRow("vin", "Входное напряжение питания Vin", 2.0, 8.0, 0.1, 4.0, "В") +
      rangeRow("vout", "Выходное напряжение Vout", 0.8, 6.0, 0.1, 3.3, "В") +
      "</div>" +
      '<div class="tc-row" style="margin:0 0 12px">' +
      '<button type="button" class="btn btn-sm" data-preset-f="10">10 Гц</button>' +
      '<button type="button" class="btn btn-sm" data-preset-f="1000">1 кГц</button>' +
      '<button type="button" class="btn btn-sm" data-preset-f="10000">10 кГц</button>' +
      '<button type="button" class="btn btn-sm" data-preset-f="100000">100 кГц</button>' +
      '<button type="button" class="btn btn-sm" data-preset-f="350000">350 кГц (дно провала)</button>' +
      '<button type="button" class="btn btn-sm" data-preset-f="1000000">1 МГц</button>' +
      '<button type="button" class="btn btn-sm" data-preset-dropout="1">Пример нехватки dropout: Vin=3,5, Vout=3,3</button>' +
      "</div>" +
      '<div class="mathbox" style="text-align:left"><div class="math-main" style="font-size:13.5px">K = 10^(PSRR / 20)   →   остаток помехи на выходе = V_помехи_вх / K [мВ]</div>' +
      '<div class="math-note">Кривая — иллюстративная модель формы графика JPG 16 (~72 дБ на 10–1000 Гц, спад к 10 кГц, провал ~10 дБ в зоне 300–450 кГц и умеренный подъём к 1 МГц). Проверка dropout — учебная модель лектора V_dropout ≈ 0,3 В (SRT 5099.74 и 5103.78).</div></div>' +
      '<div class="w-metrics">' +
      '<div class="w-met"><div class="m-val" data-out="f">—</div><div class="m-lbl">Частота помехи</div></div>' +
      '<div class="w-met"><div class="m-val" data-out="psrr">—</div><div class="m-lbl">PSRR модели на этой частоте (дБ)</div></div>' +
      '<div class="w-met"><div class="m-val" data-out="k">—</div><div class="m-lbl">Ослабление K = 10^(PSRR/20) (раз)</div></div>' +
      '<div class="w-met"><div class="m-val" data-out="rem">—</div><div class="m-lbl">Остаток помехи на выходе (мВ)</div></div>' +
      '<div class="w-met"><div class="m-val" data-out="head">—</div><div class="m-lbl">Запас Vin − Vout (В)</div></div>' +
      "</div>" +
      '<div class="w-svg-wrap" data-role="svg"></div>' +
      '<div class="w-status ok" data-role="status"></div>';

    const posInput = mount.querySelector('input[data-field="freqPos"]');
    function currentF() {
      const pos = parseFloat(posInput.value) || 0;
      return Math.pow(10, 1 + 5 * pos / 1000); // 10^1 = 10 Hz .. 10^6 = 1,000,000 Hz
    }
    function humanHz(f) {
      if (f < 1000) return fmt(f, f < 10 ? 1 : 0) + " Гц";
      if (f < 1e6) return fmt(f / 1000, f < 10000 ? 2 : 1) + " кГц (" + fmt(f, 0) + " Гц)";
      return fmt(f / 1e6, 3) + " МГц (" + fmt(f, 0) + " Гц)";
    }
    function num(f) {
      const inp = mount.querySelector('input[data-field="' + f + '"]');
      return inp ? (parseFloat(inp.value) || 0) : 0;
    }
    function out(k) { return mount.querySelector('[data-out="' + k + '"]'); }

    function update() {
      const f = currentF();
      const psrr = psrrAtFreq(f);
      const K = Math.pow(10, psrr / 20);
      const amp = num("amp");
      const rem = amp / K;
      const vin = num("vin"), vout = num("vout");
      const head = vin - vout;

      setText(mount.querySelector('[data-val-for="freq"]'), humanHz(f) + " (лог. положение " + posInput.value + ")");
      setText(mount.querySelector('[data-val-for="amp"]'), fmt(amp, 0) + " мВ");
      setText(mount.querySelector('[data-val-for="vin"]'), fmt(vin, 2) + " В");
      setText(mount.querySelector('[data-val-for="vout"]'), fmt(vout, 2) + " В");

      setText(out("f"), humanHz(f));
      setText(out("psrr"), fmt(psrr, 1) + " дБ");
      setText(out("k"), fmt(K, 2) + "×");
      setText(out("rem"), fmt(rem, 3) + " мВ");
      setText(out("head"), fmt(head, 2) + " В");

      const left = 62, right = 830, top = 30, bot = 235;
      function xLog(lf) { return left + ((lf - 1) / 5) * (right - left); }
      function yDb(db) { return bot - (db / 85) * (bot - top); }
      let path = "";
      for (let i = 0; i <= 200; i++) {
        const lf = 1 + 5 * i / 200;
        path += (i === 0 ? "M" : "L") + fx(xLog(lf), 1) + "," + fx(yDb(psrrAtFreq(Math.pow(10, lf))), 1) + " ";
      }
      const px = xLog(Math.log10(f)), py = yDb(psrr);
      let ticks = "";
      const tickDefs = [[10, "10 Гц"], [100, "100"], [1000, "1 кГц"], [10000, "10 кГц"], [100000, "100 кГц"], [1000000, "1 МГц"]];
      tickDefs.forEach(function (tk) {
        const x = xLog(Math.log10(tk[0]));
        ticks += '<line x1="' + x + '" y1="' + bot + '" x2="' + x + '" y2="' + (bot + 5) + '" stroke="#475569"/>' +
          '<text x="' + x + '" y="' + (bot + 21) + '" text-anchor="middle" fill="#334155" font-size="11">' + tk[1] + "</text>";
      });
      const svg =
        '<svg viewBox="0 0 880 285" style="width:100%;height:auto;display:block;background:#f8fafc" role="img" aria-label="Кривая PSRR модели">' +
        '<rect x="' + xLog(Math.log10(300000)) + '" y="' + top + '" width="' + (xLog(Math.log10(450000)) - xLog(Math.log10(300000))) + '" height="' + (bot - top) + '" fill="#fee2e2" opacity="0.7"/>' +
        '<text x="' + ((xLog(Math.log10(300000)) + xLog(Math.log10(450000))) / 2) + '" y="' + (top + 14) + '" text-anchor="middle" fill="#b91c1c" font-size="10.5">дыра ~10 дБ</text>' +
        '<line x1="' + left + '" y1="' + top + '" x2="' + left + '" y2="' + bot + '" stroke="#475569" stroke-width="1.5"/>' +
        '<line x1="' + left + '" y1="' + bot + '" x2="' + right + '" y2="' + bot + '" stroke="#475569" stroke-width="1.5"/>' +
        '<text x="' + (left - 8) + '" y="' + (yDb(70) + 4) + '" text-anchor="end" fill="#475569" font-size="11">70 дБ</text>' +
        '<text x="' + (left - 8) + '" y="' + (yDb(40) + 4) + '" text-anchor="end" fill="#475569" font-size="11">40</text>' +
        '<text x="' + (left - 8) + '" y="' + (yDb(10) + 4) + '" text-anchor="end" fill="#475569" font-size="11">10</text>' +
        ticks +
        '<path d="' + path + '" fill="none" stroke="#1d4ed8" stroke-width="3"/>' +
        '<line x1="' + px + '" y1="' + py + '" x2="' + px + '" y2="' + bot + '" stroke="#dc2626" stroke-dasharray="4,3"/>' +
        '<circle cx="' + px + '" cy="' + py + '" r="6" fill="#dc2626" stroke="#fff" stroke-width="2"/>' +
        '<text x="' + Math.min(right - 130, Math.max(left + 4, px - 30)) + '" y="' + Math.max(top + 32, py - 12) + '" fill="#dc2626" font-size="12" font-weight="700">PSRR = ' + fmt(psrr, 1) + ' дБ</text>' +
        '<text x="' + left + '" y="276" fill="#64748b" font-size="11">Модель формы кривой по JPG 16 «PSRR- Linear regulator» (иллюстративная, не паспорт измерений даташита)</text>' +
        "</svg>";
      setHTML(mount.querySelector('[data-role="svg"]'), svg);

      if (head + 1e-9 < 0.3) {
        setStatus(mount, "bad", "Ошибка: Недостаточный учебный запас напряжения LDO (dropout)! Сейчас Vin − Vout = " + fmt(vin, 2) + " − " + fmt(vout, 2) + " = <b>" + fmt(head, 2) + " В</b>, а учебный запас dropout нашей модели ≈ <b>0,3 В</b>. " + (Math.abs(vin - 3.5) < 0.005 && Math.abs(vout - 3.3) < 0.005 ? "Именно пример из главы: при выходе 3,3 В и входе 3,5 В запас всего 0,2 В &lt; 0,3 В!" : "Увеличьте Vin хотя бы до " + fmt(vout + 0.3, 2) + " В.") + " Даже хороший PSRR бесполезен, если чип выпал из стабилизации!");
      } else {
        setStatus(mount, "ok", "OK: Учебный запас напряжения соблюдён: Vin − Vout = " + fmt(vin, 2) + " − " + fmt(vout, 2) + " = <b>" + fmt(head, 2) + " В ≥ 0,3 В</b>. На частоте помехи PSRR модели равен <b>" + fmt(psrr, 1) + " дБ</b> → K = 10^(PSRR/20) = <b>" + fmt(K, 2) + "</b>, входная помеха " + fmt(amp, 1) + " мВ ослабляется до остатка <b>" + fmt(rem, 3) + " мВ</b> на выходе.");
      }
    }

    mount.querySelectorAll("[data-preset-f]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        const targetF = parseFloat(btn.getAttribute("data-preset-f"));
        const pos = Math.round(((Math.log10(targetF) - 1) / 5) * 1000);
        posInput.value = String(pos);
        update();
      });
    });
    const dropBtn = mount.querySelector("[data-preset-dropout]");
    if (dropBtn) {
      dropBtn.addEventListener("click", function () {
        const vinInp = mount.querySelector('input[data-field="vin"]');
        const voutInp = mount.querySelector('input[data-field="vout"]');
        if (vinInp) vinInp.value = "3.5";
        if (voutInp) voutInp.value = "3.3";
        update();
      });
    }
    bindFields(mount, update);
    update();
  }

  /* ===================================================================
   * 5. ferrite (Chapter 7): 5 BLM codes, Z(f) RLC curves, 0402(1A)/0805(6A), I, DCR
   * =================================================================== */
  const FERRITE_MODELS = [
    { code: "BLM21PG220SN1", frMHz: 35, rp: 90, z100: 22, col: "#2563eb" },
    { code: "BLM21PG300SN1", frMHz: 65, rp: 140, z100: 30, col: "#0891b2" },
    { code: "BLM21PG600SN1", frMHz: 140, rp: 210, z100: 60, col: "#059669" },
    { code: "BLM21PG221SN1", frMHz: 280, rp: 360, z100: 180, col: "#7c3aed" },
    { code: "BLM21PG331SN1", frMHz: 520, rp: 520, z100: 240, col: "#ea580c" }
  ];
  FERRITE_MODELS.forEach(function (m) {
    const w = 2 * Math.PI * 100e6;
    const wr = 2 * Math.PI * m.frMHz * 1e6;
    const B = Math.sqrt(1 / (m.z100 * m.z100) - 1 / (m.rp * m.rp));
    m.L = Math.abs(1 / w - w / (wr * wr)) / B;
    m.Cp = 1 / (wr * wr * m.L);
  });
  function ferriteZ(fHz, m) {
    const w = 2 * Math.PI * fHz;
    const G = 1 / m.rp;
    const B = w * m.Cp - 1 / (w * m.L);
    return 1 / Math.sqrt(G * G + B * B);
  }

  function mountFerrite(mount) {
    const opts = FERRITE_MODELS.map(function (m, i) {
      return '<option value="' + i + '">' + m.code + "</option>";
    }).join("");
    mount.innerHTML =
      '<div class="w-controls">' +
      '<div class="w-ctrl"><label><span>Модель из 5 кодов Murata на JPG 17</span></label><select data-field="model" aria-label="Код модели феррита">' + opts + "</select></div>" +
      '<div class="w-ctrl"><label><span>Корпус (типоразмер из кадра)</span></label><select data-field="pkg" aria-label="Типоразмер корпуса 0402 или 0805">' +
      '<option value="0402">0402 (1 A) — лимит 1 А</option><option value="0805">0805 (6 A) — лимит 6 А</option></select></div>' +
      '<div class="w-ctrl"><label><span>Ток нагрузки I, А</span></label><input type="number" data-field="i" aria-label="Ток нагрузки в амперах" min="0" max="10" step="0.1" value="0.5"></div>' +
      '<div class="w-ctrl"><label><span>DCR — сопротивление DC, Ω</span></label><input type="number" data-field="dcr" aria-label="Сопротивление DCR в омах" min="0" max="5" step="0.001" value="0.01"></div>' +
      rangeRow("freqMHz", "Частота шума (ползунок от 1 до 1000 МГц)", 1, 1000, 1, 100, "МГц") +
      "</div>" +
      '<div class="mathbox" style="text-align:left"><div class="math-main" style="font-size:13.5px">Постоянный ток: U = I·DCR [В] (в мВ ×1000),  тепло P = I²·DCR [Вт] (в мВт ×1000)</div>' +
      '<div class="math-note">Импеданс высокочастотной модели рисуется как параллельный RLC-контур: Z(f) = 1 / √((1/R_p)² + (ωC_p − 1/(ωL))²), где L и C_p выбраны так, чтобы f_рез = 1/(2π√(LC_p)) стояла на своей точке диапазона 35–520 МГц, а пять кривых читались в шкале кадра Z = 0…600 Ом (1…1000 МГц).</div></div>' +
      '<div class="w-metrics">' +
      '<div class="w-met"><div class="m-val" data-out="zF">—</div><div class="m-lbl">Z(f) выбранной кривой на частоте шума (Ω)</div></div>' +
      '<div class="w-met"><div class="m-val" data-out="z100">—</div><div class="m-lbl">Z модели на 100 МГц (Ω)</div></div>' +
      '<div class="w-met"><div class="m-val" data-out="uDrop">—</div><div class="m-lbl">Падение U = I·DCR (мВ)</div></div>' +
      '<div class="w-met"><div class="m-val" data-out="pHeat">—</div><div class="m-lbl">Тепло P = I²·DCR (мВт)</div></div>' +
      '<div class="w-met"><div class="m-val" data-out="lim">—</div><div class="m-lbl">Ориентир макс. тока корпуса (А)</div></div>' +
      "</div>" +
      '<div class="w-svg-wrap" data-role="svg"></div>' +
      '<p class="small muted" style="margin:6px 2px 10px">иллюстративная форма кривой Z(f) по JPG 17, точные значения — по кривой даташита производителя</p>' +
      '<div class="w-status ok" data-role="status"></div>';

    function out(k) { return mount.querySelector('[data-out="' + k + '"]'); }
    function val(f, def) {
      const el = mount.querySelector('[data-field="' + f + '"]');
      if (!el) return def;
      if (el.tagName === "SELECT") return el.value;
      const v = parseFloat(el.value);
      return isNaN(v) ? def : v;
    }

    function update() {
      const mi = Math.max(0, Math.min(4, parseInt(val("model", 0), 10) || 0));
      const m = FERRITE_MODELS[mi];
      const pkg = String(val("pkg", "0402"));
      const lim = pkg === "0805" ? 6 : 1;
      const i = Math.max(0, val("i", 0.5));
      const dcr = Math.max(0, val("dcr", 0.01));
      const fMHz = Math.max(1, Math.min(1000, val("freqMHz", 100)));
      const zHere = ferriteZ(fMHz * 1e6, m);
      const zAt100 = ferriteZ(100e6, m);
      const uMV = i * dcr * 1000;
      const pMW = i * i * dcr * 1000;

      setText(mount.querySelector('[data-val-for="freqMHz"]'), fmt(fMHz, 0) + " МГц");
      setText(out("zF"), fmt(zHere, 1) + " Ω");
      setText(out("z100"), fmt(zAt100, 1) + " Ω");
      setText(out("uDrop"), fmt(uMV, 3) + " мВ");
      setText(out("pHeat"), fmt(pMW, 3) + " мВт");
      setText(out("lim"), lim + " А");

      const left = 62, right = 830, top = 28, bot = 240;
      const maxZ = 600; // axis exactly 0..600 Ω with step 100 as on JPG 17!
      function xLogMhz(fM) { return left + (Math.log10(fM) / 3) * (right - left); }
      function yZ(z) { return bot - (Math.min(maxZ, z) / maxZ) * (bot - top); }
      let grid = "";
      for (let gz = 0; gz <= 600; gz += 100) {
        const yy = yZ(gz);
        grid += '<line x1="' + left + '" y1="' + yy + '" x2="' + right + '" y2="' + yy + '" stroke="#e2e8f0" stroke-width="1"/>' +
          '<text x="' + (left - 7) + '" y="' + (yy + 4) + '" text-anchor="end" fill="#475569" font-size="10.5">' + gz + "</text>";
      }
      [[1, "1"], [10, "10"], [100, "100 МГц"], [1000, "1000 МГц"]].forEach(function (tf) {
        const xx = xLogMhz(tf[0]);
        grid += '<text x="' + xx + '" y="' + (bot + 20) + '" text-anchor="middle" fill="#334155" font-size="11">' + tf[1] + "</text>";
      });
      // Draw all 5 curves pale and selected one bright
      FERRITE_MODELS.forEach(function (mm, idx) {
        let p = "";
        for (let k = 0; k <= 160; k++) {
          const fm = Math.pow(10, 3 * k / 160); // 1..1000 MHz log
          p += (k === 0 ? "M" : "L") + fx(xLogMhz(fm), 1) + "," + fx(yZ(ferriteZ(fm * 1e6, mm)), 1) + " ";
        }
        const sel = idx === mi;
        grid += '<path d="' + p + '" fill="none" stroke="' + mm.col + '" stroke-width="' + (sel ? "3.5" : "1.4") + '" opacity="' + (sel ? "1" : "0.35") + '"/>';
      });
      // Legend of 5 codes along bottom/top
      FERRITE_MODELS.forEach(function (mm, idx) {
        const colX = 12 + idx * 172;
        grid += '<rect x="' + colX + '" y="262" width="10" height="10" rx="2" fill="' + mm.col + '" opacity="' + (idx === mi ? "1" : "0.45") + '"/>' +
          '<text x="' + (colX + 14) + '" y="271" fill="' + (idx === mi ? "#0f172a" : "#64748b") + '" font-size="10" font-weight="' + (idx === mi ? "700" : "400") + '">' + mm.code + "</text>";
      });
      const px = xLogMhz(fMHz), py = yZ(zHere);
      const svg =
        '<svg viewBox="0 0 880 290" style="width:100%;height:auto;display:block;background:#f8fafc" role="img" aria-label="Кривые импеданса Z(f) пяти моделей">' +
        '<line x1="' + xLogMhz(100) + '" y1="' + top + '" x2="' + xLogMhz(100) + '" y2="' + bot + '" stroke="#94a3b8" stroke-dasharray="3,4"/>' +
        grid +
        '<line x1="' + left + '" y1="' + top + '" x2="' + left + '" y2="' + bot + '" stroke="#475569" stroke-width="1.5"/>' +
        '<line x1="' + left + '" y1="' + bot + '" x2="' + right + '" y2="' + bot + '" stroke="#475569" stroke-width="1.5"/>' +
        '<circle cx="' + px + '" cy="' + py + '" r="6" fill="' + m.col + '" stroke="#fff" stroke-width="2"/>' +
        '<text x="' + Math.min(right - 170, Math.max(left + 4, px + 8)) + '" y="' + Math.max(top + 15, py - 10) + '" fill="' + m.col + '" font-size="12" font-weight="700">' + m.code + ": Z = " + fmt(zHere, 1) + " Ω</text>" +
        '<text x="' + left + '" y="' + (bot + 35) + '" fill="#64748b" font-size="10.5">Оси как на JPG 17: частота по горизонтали 1…1000 МГц (логарифмическая), импеданс по вертикали 0…600 Ω с шагом 100 Ω</text>' +
        "</svg>";
      setHTML(mount.querySelector('[data-role="svg"]'), svg);

      if (i > lim + 1e-9) {
        setStatus(mount, "bad", "Ошибка: Ток нагрузки <b>I = " + fmt(i, 2) + " А</b> превышает рейтинг выбранного корпуса <b>" + (lim === 1 ? "0402 (1 A)" : "0805 (6 A)") + "</b> (лимит модели = " + lim + " А)! Даже маленькое падение U = I·DCR = " + fmt(uMV, 3) + " мВ и тепло P = I²·DCR = " + fmt(pMW, 3) + " мВт не отменяют превышения токового рейтинга корпуса. Выберите бóльший корпус (для 1,6 А — 0805 (6 A)!) или уменьшите ток.");
      } else {
        setStatus(mount, "ok", "OK: Ток <b>I = " + fmt(i, 2) + " А</b> в пределах лимита корпуса «" + pkg + " (" + lim + " A)» (до " + lim + " А). На DCR = " + fmt(dcr, 3) + " Ω падение постоянного напряжения всего <b>U = I·DCR = " + fmt(uMV, 3) + " мВ</b>, тепло <b>P = I²·DCR = " + fmt(pMW, 3) + " мВт</b>; на частоте шума " + fmt(fMHz, 0) + " МГц кривая модели даёт Z ≈ " + fmt(zHere, 1) + " Ω.");
      }
    }
    bindFields(mount, update);
    update();
  }

  /* ===================================================================
   * 6. mic68200 (Chapter 8): 3 stages 3.3 / 2.5 / 1.8 V, Source is 5 V, EN source selects,
   * POR logic levels via pull-up, Vcc + 0.3 V rule, slider t and Play button
   * =================================================================== */
  function mountMic68200(mount) {
    const selSrc = (field, opts, defVal) => {
      return opts.map(function (o) {
        return '<option value="' + o[0] + '"' + (String(o[0]) === String(defVal) ? " selected" : "") + ">" + esc(o[1]) + "</option>";
      }).join("");
    };
    const srcOpts23 = [
      ["0", "5 В сразу"],
      ["1", "OUT предыдущей"],
      ["2", "POR предыдущей через pull-up"]
    ];
    mount.innerHTML =
      '<div class="w-controls">' +
      rangeRow("tramp", "Время нарастания (рампа OUT), мс", 1, 15, 0.5, 5, "мс") +
      rangeRow("ppor", "Порог готовности POR (% от номинала)", 50, 100, 5, 90, "%") +
      rangeRow("venTh", "Учебный порог входа EN, В", 0.5, 4.0, 0.1, 1.5, "В") +
      rangeRow("vPull", "Шина pull-up для Open-Drain POR (В)", 1.0, 6.5, 0.1, 5.0, "В") +
      rangeRow("vinChip", "Питание IN/Vcc ступеней для потолка «Vcc + 0,3 В» (В)", 2.0, 6.5, 0.1, 5.0, "В") +
      '<div class="w-ctrl"><label><span>EN ступени 1 (3,3 В)</span></label><select data-field="mode0" aria-label="Источник EN ступени 1"><option value="0" selected>5 В сразу (старт первой ступени)</option></select></div>' +
      '<div class="w-ctrl"><label><span>EN ступени 2 (2,5 В)</span></label><select data-field="mode1" aria-label="Источник EN ступени 2">' + selSrc("mode1", srcOpts23, "2") + "</select></div>" +
      '<div class="w-ctrl"><label><span>EN ступени 3 (1,8 В)</span></label><select data-field="mode2" aria-label="Источник EN ступени 3">' + selSrc("mode2", srcOpts23, "2") + "</select></div>" +
      rangeRow("d2", "Учебная задержка сигнала 5 В на EN2, мс", 0, 20, 0.5, 0, "мс") +
      rangeRow("d3", "Учебная задержка сигнала 5 В на EN3, мс", 0, 20, 0.5, 0, "мс") +
      '<div class="w-ctrl" style="grid-column:1 / -1"><label><span>Ползунок времени t (мс, от 0 до 60 мс)</span><span class="mono" data-val-for="t">t = 0 мс</span></label>' +
      '<input type="range" data-field="t" aria-label="Текущее время модели в миллисекундах" min="0" max="60" step="0.1" value="0"></div>' +
      "</div>" +
      '<div class="tc-row" style="margin-bottom:10px"><button type="button" class="btn btn-primary btn-sm" data-role="play">Пуск</button>' +
      '<button type="button" class="btn btn-sm" data-role="reset-t">Сброс t в 0</button>' +
      '<span class="small muted">Цель задачи JPG 22 (учебное упражнение): «Source is 5 V», порядок 3,3 В → 2,5 В → 1,8 В («Use En pin»).</span></div>' +
      '<div class="mathbox" style="text-align:left"><div class="math-main" style="font-size:12.8px">Модель лектора «по смыслу», параметры времени учебные: t_ready_POR(i) = t_start(i) + t_ramp · (POR% / 100)</div>' +
      '<div class="math-note">EN от «POR через pull-up» стартует ступень только в момент отпускания линии предыдущим Open-Drain POR; EN от «OUT предыдущей» стартует, когда плавный выход пересекает порог EN. Правило пина: шина pull-up ≤ Vin_чипа + 0,3 В (SRT 8815.8).</div></div>' +
      '<div class="w-metrics">' +
      '<div class="w-met"><div class="m-val" data-out="v1">—</div><div class="m-lbl">OUT1 при текущем t (цель 3,3 В)</div></div>' +
      '<div class="w-met"><div class="m-val" data-out="v2">—</div><div class="m-lbl">OUT2 при текущем t (цель 2,5 В)</div></div>' +
      '<div class="w-met"><div class="m-val" data-out="v3">—</div><div class="m-lbl">OUT3 при текущем t (цель 1,8 В)</div></div>' +
      '<div class="w-met"><div class="m-val" data-out="ts0">—</div><div class="m-lbl">Момент старта EN1 (мс)</div></div>' +
      '<div class="w-met"><div class="m-val" data-out="ts1">—</div><div class="m-lbl">Момент старта EN2 (мс)</div></div>' +
      '<div class="w-met"><div class="m-val" data-out="ts2">—</div><div class="m-lbl">Момент старта EN3 (мс)</div></div>' +
      "</div>" +
      '<div class="w-svg-wrap" data-role="svg"></div>' +
      '<div class="w-status ok" data-role="status"></div>';

    const target = [3.3, 2.5, 1.8];
    const cols = ["#1d4ed8", "#ea580c", "#16a34a"];
    const labelsOut = ["OUT1 (3,3 В)", "OUT2 (2,5 В)", "OUT3 (1,8 В)"];
    const tInput = mount.querySelector('input[data-field="t"]');
    let raf = null;
    let lastTs = 0;
    let tSim = 0;

    function num(f) {
      const inp = mount.querySelector('input[data-field="' + f + '"]');
      return inp ? (parseFloat(inp.value) || 0) : 0;
    }
    function out(k) { return mount.querySelector('[data-out="' + k + '"]'); }

    function computeTimeline() {
      const tr = Math.max(0.2, num("tramp"));
      const p = num("ppor") / 100;
      const ven = num("venTh");
      const modes = [
        mount.querySelector('[data-field="mode0"]').value,
        mount.querySelector('[data-field="mode1"]').value,
        mount.querySelector('[data-field="mode2"]').value
      ];
      const dly = [0, num("d2"), num("d3")];
      const tStart = [0, 0, 0];
      for (let i = 0; i < 3; i++) {
        if (i === 0 || modes[i] === "0") {
          tStart[i] = dly[i];
        } else {
          // event on previous stage (index i-1) plus optional timer offset dly[i] for manual shifts
          const prevTr = tr;
          const evP = tStart[i - 1] + prevTr * p;
          if (modes[i] === "2") {
            tStart[i] = evP; // POR model pure event; dly sliders only for "5V immediately" mode
          } else {
            // OUT previous crosses v_en_th (cap fraction <= 1.1 to allow slightly above nominal too, simple linear fraction of nominal)
            const frac = Math.min(1, ven / target[i - 1]);
            const evO = tStart[i - 1] + prevTr * frac;
            tStart[i] = evO;
          }
        }
      }
      const tRun = tStart.map(function (ts) { return ts + tr * p; });
      return { tr: tr, p: p, modes: modes, tStart: tStart, tRun: tRun };
    }

    function vOut(i, t, tl) {
      const ts = tl.tStart[i];
      if (t <= ts) return 0;
      const dt = t - ts;
      if (dt >= tl.tr) return target[i];
      return target[i] * (dt / tl.tr);
    }

    function stopAnim() {
      if (raf !== null) {
        cancelAnimationFrame(raf);
        raf = null;
      }
      const b = mount.querySelector('[data-role="play"]');
      if (b) b.textContent = "Пуск";
    }

    function update() {
      const tl = computeTimeline();
      const tNow = parseFloat(tInput.value) || 0;
      tSim = tNow;
      setText(mount.querySelector('[data-val-for="tramp"]'), fmt(tl.tr, 1) + " мс");
      setText(mount.querySelector('[data-val-for="ppor"]'), fmt(num("ppor"), 0) + " %");
      setText(mount.querySelector('[data-val-for="venTh"]'), fmt(num("venTh"), 1) + " В");
      setText(mount.querySelector('[data-val-for="vPull"]'), fmt(num("vPull"), 1) + " В");
      setText(mount.querySelector('[data-val-for="vinChip"]'), fmt(num("vinChip"), 1) + " В");
      setText(mount.querySelector('[data-val-for="d2"]'), fmt(num("d2"), 1) + " мс");
      setText(mount.querySelector('[data-val-for="d3"]'), fmt(num("d3"), 1) + " мс");
      setText(mount.querySelector('[data-val-for="t"]'), "t = " + fmt(tNow, 1) + " мс");

      const v1 = vOut(0, tNow, tl), v2 = vOut(1, tNow, tl), v3 = vOut(2, tNow, tl);
      setText(out("v1"), fmt(v1, 2) + " В");
      setText(out("v2"), fmt(v2, 2) + " В");
      setText(out("v3"), fmt(v3, 2) + " В");
      setText(out("ts0"), fmt(tl.tStart[0], 2) + " мс");
      setText(out("ts1"), fmt(tl.tStart[1], 2) + " мс");
      setText(out("ts2"), fmt(tl.tStart[2], 2) + " мс");

      // SVG: left 62, right 840, top 24, bottom 240, tMax = max(30, ceil(maxTStart+tr+5)) ms -> mapped to slider max or fixed scale
      const maxTime = Math.max(40, tl.tStart[2] + tl.tr + 10, tl.tStart[1] + tl.tr + 10, 25);
      const left = 58, right = 845, top = 24, bot = 236;
      const maxY = Math.max(6.0, num("vPull") + 0.6, num("vinChip") + 0.3 + 0.6);
      function xT(ms) { return left + (ms / maxTime) * (right - left); }
      function yV(v) { return bot - (v / maxY) * (bot - top); }

      let svg = '<svg viewBox="0 0 880 305" style="width:100%;height:auto;display:block;background:#f8fafc" role="img" aria-label="Кривые последовательности включения MIC68200">';
      // Grid for volts 0,1,2,3,3.3,4,5...
      [0, 1, 2, 3, 4, 5].forEach(function (vv) {
        svg += '<line x1="' + left + '" y1="' + yV(vv) + '" x2="' + right + '" y2="' + yV(vv) + '" stroke="#e2e8f0" stroke-width="1"/>' +
          '<text x="' + (left - 6) + '" y="' + (yV(vv) + 4) + '" text-anchor="end" fill="#64748b" font-size="10">' + vv + " В</text>";
      });
      // Target dashed lines for 3.3, 2.5, 1.8
      target.forEach(function (tv, idx) {
        svg += '<line x1="' + left + '" y1="' + yV(tv) + '" x2="' + right + '" y2="' + yV(tv) + '" stroke="' + cols[idx] + '" stroke-dasharray="4,5" stroke-width="1" opacity="0.65"/>';
      });
      // Ceiling line vinChip + 0.3 V
      const ceil = num("vinChip") + 0.3;
      svg += '<line x1="' + left + '" y1="' + yV(ceil) + '" x2="' + right + '" y2="' + yV(ceil) + '" stroke="#dc2626" stroke-dasharray="8,4" stroke-width="1.6"/>';
      svg += '<text x="' + (right - 5) + '" y="' + (yV(ceil) - 5) + '" text-anchor="end" fill="#dc2626" font-size="11" font-weight="700">Предел «Vcc + 0,3 В» = ' + fmt(ceil, 1) + " В</text>";

      // Logic / POR pull-up waveforms for POR1 and POR2 (levels 0 and v_pull), drawn as step lines
      const vP = num("vPull");
      const ready1 = tl.tRun[0], ready2 = tl.tRun[1]; // POR active high after reaching p_por percent
      const porPaths = [
        { r: ready1, col: "#0d9488", lbl: "POR1→EN2 (линия POR1)" },
        { r: ready2, col: "#9333ea", lbl: "POR2→EN3 (линия POR2)" }
      ];
      porPaths.forEach(function (pp) {
        const x0 = left, xr = xT(pp.r), xe = right;
        const yLo = yV(0), yHi = yV(vP);
        svg += '<path d="M' + x0 + ',' + yLo + ' L' + xr + ',' + yLo + ' L' + xr + ',' + yHi + ' L' + xe + ',' + yHi + '" fill="none" stroke="' + pp.col + '" stroke-width="2" stroke-dasharray="7,3" opacity="0.9"/>';
      });

      // Output curves
      for (let s = 0; s < 3; s++) {
        const ts = tl.tStart[s], tr = tl.tr, tv = target[s];
        const p = "M" + xT(0) + "," + yV(0) + " L" + xT(ts) + "," + yV(0) + " L" + xT(ts + tr) + "," + yV(tv) + " L" + xT(maxTime) + "," + yV(tv);
        svg += '<path d="' + p + '" fill="none" stroke="' + cols[s] + '" stroke-width="3.2"/>';
        svg += '<text x="' + Math.min(right - 95, xT(ts + tr) + 4) + '" y="' + (yV(tv) - 7) + '" fill="' + cols[s] + '" font-size="12" font-weight="700">' + labelsOut[s] + "</text>";
      }

      // Current time vertical line & value markers
      const xt = xT(Math.min(maxTime, tNow));
      svg += '<line x1="' + xt + '" y1="' + top + '" x2="' + xt + '" y2="' + bot + '" stroke="#0f172a" stroke-width="2"/>';
      for (let s = 0; s < 3; s++) {
        svg += '<circle cx="' + xt + '" cy="' + yV(vOut(s, tNow, tl)) + '" r="4.5" fill="' + cols[s] + '" stroke="#fff" stroke-width="1.5"/>';
      }
      svg += '<text x="' + Math.min(right - 90, xt + 6) + '" y="' + (top + 13) + '" fill="#0f172a" font-size="12" font-weight="700">t = ' + fmt(tNow, 1) + " мс</text>";
      // Time ticks
      [0, 10, 20, 30, 40, 50, 60].forEach(function (tk) {
        if (tk <= maxTime) svg += '<text x="' + xT(tk) + '" y="' + (bot + 18) + '" text-anchor="middle" fill="#334155" font-size="11">' + tk + " мс</text>";
      });
      svg += '<text x="' + left + '" y="285" fill="#0d9488" font-size="11" font-weight="600">Штриховые ступени — сигналы POR (Open-Drain): 0 В, когда держат к нулю; верхний уровень Open-Drain POR равен напряжению шины pull-up = ' + fmt(vP, 1) + " В!</text>";
      svg += '<text x="' + left + '" y="301" fill="#64748b" font-size="10.5">Общий источник IN = ' + fmt(num("vinChip"), 1) + " В на старте (JPG 22: «Source is 5 V», IN = 5 В); рампа нарастания t_ramp = " + fmt(tl.tr, 1) + " мс — учебный параметр модели</text>";
      svg += "</svg>";
      setHTML(mount.querySelector('[data-role="svg"]'), svg);

      // Status logic strictly per desc:
      // ok ONLY if order of entering working mode is 3.3 -> 2.5 -> 1.8 (here tl.tRun strictly increasing in stage order AND strictly separated moments) AND pull-up voltage <= Vin_chip + 0.3
      const pullOk = vP <= ceil + 1e-9;
      // Also compute actual sequence of stages reaching working level (group simultaneous moments within 1e-6)
      const entries = [
        { s: 0, t: tl.tRun[0], v: target[0] },
        { s: 1, t: tl.tRun[1], v: target[1] },
        { s: 2, t: tl.tRun[2], v: target[2] }
      ].sort(function (a, b) { return a.t - b.t; });
      const seqStrict = entries[0].s === 0 && entries[1].s === 1 && entries[2].s === 2 &&
        (tl.tRun[0] < tl.tRun[1] - 1e-6) && (tl.tRun[1] < tl.tRun[2] - 1e-6);

      const actualText = entries.map(function (e) { return fmt(e.v, 1) + " В (t=" + fmt(e.t, 2) + " мс)"; }).join(" → ");
      if (!pullOk) {
        setStatus(mount, "bad", "Ошибка: Перенапряжение подтяжки EN (правило речи «Vcc + 0,3 В»)! Шина pull-up Open-Drain POR = <b>" + fmt(vP, 2) + " В</b> превышает потолок пина при Vin_чипа = " + fmt(num("vinChip"), 2) + " В: максимальный рейтинг = <b>" + fmt(ceil, 2) + " В</b>! Снижайте напряжение подтяжки pull-up (например подтягивайте к согласованному напряжению) или повышайте разрешённое питание IN чипа.");
      } else if (!seqStrict) {
        setStatus(mount, "bad", "Ошибка: Нарушен заданный порядок очередности! На кадре JPG 22 требуется <b>3,3 В → 2,5 В → 1,8 В</b>, а в нашей учебной модели фактический порядок выхода ступеней в рабочий режим (достижение " + fmt(num("ppor"), 0) + " % номинала) получился: <b>" + actualText + "</b> (включились слишком рано/одновременно или не той последовательностью). Подключите EN ступеней 2 и 3 через «POR предыдущей через pull-up» или задайте разнесённые моменты старта!");
      } else {
        const pNote = (tl.modes[1] === "2" && tl.modes[2] === "2")
          ? "Цепочка «POR предыдущей через pull-up» срабатывает по факту готовности предыдущей шины (как советует лектор: подключать Enable к «Power and Reset»)."
          : (tl.modes[1] === "1" || tl.modes[2] === "1"
            ? "Внимание: выбран вариант «OUT предыдущей» — ступень включается по плавно растущему напряжению, пересёкшему порог EN (V-Out нарастает!), а не по сигналу факта стабилизации POR — для частот/нагрузки в этой модели итоговый порядок времён пока правильный."
            : "Выбран запуск «5 В сразу» с заданными временными задержками — порядок здесь задаёт учебный таймер, а не подтверждение готовности.");
        setStatus(mount, "ok", "OK: Фактический порядок выхода ступеней в рабочий режим: <b>3,3 В → 2,5 В → 1,8 В</b> (моменты: " + fmt(tl.tRun[0], 2) + ", " + fmt(tl.tRun[1], 2) + " и " + fmt(tl.tRun[2], 2) + " мс)! Шина pull-up " + fmt(vP, 2) + " В не выше потолка «Vcc + 0,3 В» = " + fmt(ceil, 2) + " В. " + pNote);
      }
    }

    function tick(ts) {
      if (raf === null) return;
      if (!lastTs) lastTs = ts;
      const dtMs = (ts - lastTs) * 0.01; // 100 ms real per 1 ms simulated? => 10x slowdown: 10 ms sim per 1 s real? Let's use 10 ms per 100 ms => 0.1*dt_ms -> 600 ms full 60ms. Better pleasant pace: 10 ms model per 1 real sec -> dt_ms*0.01 => 60 ms model in 6 real sec!
      lastTs = ts;
      tSim += dtMs;
      if (tSim >= 60) {
        tSim = 60;
        tInput.value = "60";
        update();
        stopAnim();
        return;
      }
      tInput.value = String(tSim);
      update();
      raf = requestAnimationFrame(tick);
    }

    const playBtn = mount.querySelector('[data-role="play"]');
    playBtn.addEventListener("click", function () {
      if (raf !== null) {
        stopAnim();
      } else {
        if ((parseFloat(tInput.value) || 0) >= 59.9) {
          tInput.value = "0";
          tSim = 0;
        }
        lastTs = 0;
        raf = requestAnimationFrame(tick);
        playBtn.textContent = "Пауза";
      }
    });
    const resetBtn = mount.querySelector('[data-role="reset-t"]');
    resetBtn.addEventListener("click", function () {
      stopAnim();
      tInput.value = "0";
      update();
    });
    // Inputs on all controls except t should recompute timeline (t input also updates points)
    bindFields(mount, update);
    update();
  }

  /* ===================================================================
   * 7. clock (Chapter 9): JPG 25 window model T = 1000/f ns, W = T - ts - th - J
   *    + 1ns <-> 15cm + slew rate dV/dt jitter from JPG 26 explanation
   * =================================================================== */
  function mountClock(mount) {
    mount.innerHTML =
      '<div class="w-controls">' +
      rangeRow("fMHz", "Частота клока f (МГц)", 10, 500, 5, 100, "МГц") +
      rangeRow("ts", "T-setup (нс, JPG 25 «ts - 1»)", 0, 5, 0.1, 1, "нс") +
      rangeRow("th", "T-hold (нс, JPG 25 «th - 2»)", 0, 6, 0.1, 2, "нс") +
      rangeRow("j", "Джиттер J (нс, JPG 25 «J - 0,5»)", 0, 4, 0.1, 0.5, "нс") +
      rangeRow("skewNs", "Сдвиг времени Δt для перевода по правилу «1 нс ↔ 15 см», нс", 0, 10, 0.1, 2, "нс") +
      "</div>" +
      '<div class="mathbox" style="text-align:left"><div class="math-main" style="font-size:13.5px">T = 1 / f = 1000 / f_МГц [нс];   W = T − (T_setup + T_hold + J)</div>' +
      '<div class="math-note">Учебная модель рукописного примера лектора с JPG 25 («Сейчас я просто придумываю для вас числа» — SRT 9674.5): 100 МГц → 10 нс; 10 − (1+2) − 0,5 = 6,5 нс; половина окна ±3,25 нс. Перевод длины проводника по правилу лектора «1ns ↔ 15cm»: L_см = Δt_нс · 15.</div></div>' +
      '<div class="w-metrics">' +
      '<div class="w-met"><div class="m-val" data-out="tPer">—</div><div class="m-lbl">Период T (JPG 25 «10 ns»)</div></div>' +
      '<div class="w-met"><div class="m-val" data-out="margin">—</div><div class="m-lbl">Сумма вычитаемых запасов ts+th+J (нс)</div></div>' +
      '<div class="w-met"><div class="m-val" data-out="w">—</div><div class="m-lbl">Остаток окна W (JPG 25 «6.5 ns»)</div></div>' +
      '<div class="w-met"><div class="m-val" data-out="half">—</div><div class="m-lbl">Половина окна от центра (±… нс)</div></div>' +
      '<div class="w-met"><div class="m-val" data-out="cm">—</div><div class="m-lbl">Эквивалент длины в см («1ns ↔ 15cm»)</div></div>' +
      "</div>" +
      '<div class="w-svg-wrap" data-role="svgWin"></div>' +
      '<div class="w-status ok" data-role="statusWin"></div>' +
      '<h4 style="margin:20px 0 8px;font-size:15px">Вторая мини-панель — почему «slew rate is important (sharp transition)» на JPG 26 (учебный расчёт)</h4>' +
      '<div class="w-controls">' +
      rangeRow("vn", "Шум на линии клока V_шума (мВ, учебная модель)", 1, 200, 1, 50, "мВ") +
      rangeRow("sr", "Крутизна фронта slew rate SR = dV/dt (В/нс)", 0.1, 10, 0.1, 0.5, "В/нс") +
      "</div>" +
      '<div class="w-metrics">' +
      '<div class="w-met"><div class="m-val" data-out="dtNs">—</div><div class="m-lbl">Сдвиг фронта Δt = V_шума / SR (нс)</div></div>' +
      '<div class="w-met"><div class="m-val" data-out="dtPs">—</div><div class="m-lbl">Тот же сдвиг в пикосекундах (пс)</div></div>' +
      "</div>" +
      '<div class="w-svg-wrap" data-role="svgSr"></div>';

    function num(f) {
      const inp = mount.querySelector('input[data-field="' + f + '"]');
      return inp ? (parseFloat(inp.value) || 0) : 0;
    }
    function out(k) { return mount.querySelector('[data-out="' + k + '"]'); }
    function setWStatus(kind, txt) {
      const el = mount.querySelector('[data-role="statusWin"]');
      if (el) { el.className = "w-status " + kind; el.setAttribute("data-state", kind); el.innerHTML = txt; }
    }

    function update() {
      const f = Math.max(1, num("fMHz"));
      const ts = num("ts"), th = num("th"), j = num("j"), dSk = num("skewNs");
      const T = 1000 / f;
      const margin = ts + th + j;
      const W = T - margin;
      const halfW = W / 2;
      const cmLen = dSk * 15;

      setText(mount.querySelector('[data-val-for="fMHz"]'), fmt(f, 0) + " МГц");
      setText(mount.querySelector('[data-val-for="ts"]'), fmt(ts, 1) + " нс");
      setText(mount.querySelector('[data-val-for="th"]'), fmt(th, 1) + " нс");
      setText(mount.querySelector('[data-val-for="j"]'), fmt(j, 2) + " нс");
      setText(mount.querySelector('[data-val-for="skewNs"]'), fmt(dSk, 1) + " нс");

      setText(out("tPer"), fmt(T, 2) + " ns");
      setText(out("margin"), fmt(margin, 2) + " нс");
      setText(out("w"), fmt(W, 3) + " ns");
      setText(out("half"), W > 0 ? ("±" + fmt(halfW, 3) + " ns") : ("W < 0"));
      setText(out("cm"), fmt(cmLen, 1) + " см");

      // Timeline bar drawing T, setup, hold, jitter, W
      const left = 50, width = 790, top = 42, hBar = 58;
      const span = Math.max(T, ts + th + j, 1);
      function xNs(v) { return left + (Math.max(0, v) / span) * width; }
      const x0 = xNs(0);
      let svg = '<svg viewBox="0 0 880 195" style="width:100%;height:auto;display:block;background:#f8fafc" role="img" aria-label="Временное окно тактового периода">';
      svg += '<rect x="' + left + '" y="' + top + '" width="' + (xNs(T) - left) + '" height="' + hBar + '" rx="8" fill="#e2e8f0" stroke="#94a3b8"/>';
      // Place blocks starting from left: setup (ts), hold (th), J (j), rest = W (as illustrative linear stack of deductions by lecturer's formula)
      let cur = 0;
      const blocks = [
        { v: ts, c: "#93c5fd", lbl: "ts " + fmt(ts, 1) },
        { v: th, c: "#fcd34d", lbl: "th " + fmt(th, 1) },
        { v: j, c: "#f9a8d4", lbl: "J " + fmt(j, 2) }
      ];
      blocks.forEach(function (b) {
        const xA = xNs(cur), wB = xNs(cur + b.v) - xA;
        if (wB > 0.4) {
          svg += '<rect x="' + xA + '" y="' + top + '" width="' + wB + '" height="' + hBar + '" fill="' + b.c + '" stroke="#fff" stroke-width="1"/>';
          if (wB > 26) svg += '<text x="' + (xA + wB / 2) + '" y="' + (top + 34) + '" text-anchor="middle" fill="#1e293b" font-size="11" font-weight="700">' + b.lbl + "</text>";
        }
        cur += b.v;
      });
      const wLeft = xNs(cur), wWid = Math.max(0, xNs(Math.max(cur, Math.min(T, cur + Math.max(0, W)))) - xNs(cur));
      if (W > 0) {
        const wArea = xNs(T) - wLeft;
        svg += '<rect x="' + wLeft + '" y="' + top + '" width="' + Math.max(0, wArea) + '" height="' + hBar + '" fill="#86efac" stroke="#15803d" stroke-width="1.5"/>';
        const cx = (wLeft + xNs(T)) / 2;
        svg += '<line x1="' + cx + '" y1="' + (top - 6) + '" x2="' + cx + '" y2="' + (top + hBar + 6) + '" stroke="#15803d" stroke-width="2"/>';
        svg += '<text x="' + cx + '" y="' + (top + hBar + 30) + '" text-anchor="middle" fill="#15803d" font-size="12.5" font-weight="700">W = ' + fmt(W, 3) + ' ns (±' + fmt(halfW, 3) + ')</text>';
      }
      svg += '<text x="' + left + '" y="26" fill="#0f172a" font-size="13" font-weight="700">Период T = ' + fmt(T, 3) + ' ns (f = ' + fmt(f, 0) + ' МГц) — синим ts, жёлтым th, розовым джиттер J, зелёным свободное окно W</text>';
      svg += '<text x="' + left + '" y="186" fill="#475569" font-size="12">Правило пальца лектора «1ns ↔ 15cm»: сдвиг Δt = ' + fmt(dSk, 1) + ' нс эквивалентен длине пути ' + fmt(dSk, 1) + ' × 15 см = <tspan font-weight="700">' + fmt(cmLen, 1) + " см</tspan> (учебная прикидка!)</text>";
      svg += "</svg>";
      setHTML(mount.querySelector('[data-role="svgWin"]'), svg);

      if (W <= 0) {
        setWStatus("bad", "Ошибка: Временное окно схлопнулось (W ≤ 0)! При T = " + fmt(T, 2) + " нс вычитаемые setup + hold + джиттер равны " + fmt(margin, 2) + " нс — сумма запасов не меньше самого периода! Триггеру не хватает времени на стабильное сэмплирование — риск ошибок и метастабильности.");
      } else {
        setWStatus("ok", "OK: В модели остаётся положительное временное окно <b>W = " + fmt(W, 3) + " ns</b> (в стартовом примере JPG 25 это ровно «<b>6.5 ns</b>» = 6,5 нс при f = 100 МГц, ts = 1 нс, th = 2 нс, J = 0,5 нс — речь лектора `9699.86`). От центра окна допустимый разброс — <b>±" + fmt(halfW, 3) + " ns</b>.");
      }

      // Slew rate panel update
      const vnMV = num("vn"), sr = Math.max(0.01, num("sr"));
      const dtNs = (vnMV / 1000) / sr;
      const dtPs = dtNs * 1000;
      setText(mount.querySelector('[data-val-for="vn"]'), fmt(vnMV, 0) + " мВ");
      setText(mount.querySelector('[data-val-for="sr"]'), fmt(sr, 1) + " В/нс");
      setText(out("dtNs"), fmt(dtNs, 4) + " нс");
      setText(out("dtPs"), fmt(dtPs, 2) + " пс");

      // Two line slopes crossing a threshold with noise shift
      const slLeft = 90, slRight = 800, slTop = 30, slBot = 150;
      const srRef = Math.max(10, sr * 1.4);
      const spanNs = Math.max(1, srRef / 10);
      const xSt = slLeft + 60;
      const yBotL = slBot, yTopL = slTop + 15;
      // Draw ideal steep reference slope SR vs chosen SR? Show one line with slope SR and shifted slope from noise V_n:
      const tRise = (srRef * 0.35) / sr; // time for line to cross mid threshold
      const thY = (slBot + slTop + 15) / 2;
      function yFracY(fv) { return slBot - fv * (slBot - (slTop + 15)); }
      const spanT = Math.max(1, (srRef * 0.6) / sr);
      function xx(tns) { return xSt + (tns / spanT) * (slRight - slLeft - 160); }
      const tCenter = (srRef * 0.35) / sr;
      // Ideal line passes through threshold at tCenter, slope SR (normalized height srRef*0.7 over spanT)
      const vSpan = spanT * sr; // volts traversed on drawn line
      // Instead draw simple schematic triangle slope with angle determined by SR relative to fixed reference 10 V/ns:
      const baseLen = Math.max(35, Math.min(480, (10 / sr) * 50)); // larger SR -> shorter horizontal projection (steeper visually!)
      const tShiftPx = Math.min(120, (dtPs / 120) * 28);
      const svgSr =
        '<svg viewBox="0 0 880 175" style="width:100%;height:auto;display:block;background:#f8fafc" role="img" aria-label="Крутизна фронта и сдвиг от шума">' +
        '<line x1="' + slLeft + '" y1="' + (slBot + 8) + '" x2="' + (slRight + 10) + '" y2="' + (slBot + 8) + '" stroke="#94a3b8"/>' +
        '<line x1="' + slLeft + '" y1="' + (slTop + 30) + '" x2="' + slRight + '" y2="' + (slTop + 30) + '" stroke="#64748b" stroke-dasharray="6,4"/>' +
        '<text x="' + (slLeft - 6) + '" y="' + (slTop + 34) + '" text-anchor="end" fill="#475569" font-size="11">Порог V</text>' +
        '<path d="M' + (slLeft + 20) + ',' + (slBot + 8) + ' L' + (slLeft + 20 + baseLen) + ',' + slTop + '" stroke="#1d4ed8" stroke-width="3" fill="none"/>' +
        '<path d="M' + (slLeft + 20 + tShiftPx + 40) + ',' + (slBot + 8) + ' L' + (slLeft + 20 + tShiftPx + 40 + baseLen) + ',' + slTop + '" stroke="#dc2626" stroke-width="2.5" stroke-dasharray="6,4" fill="none"/>' +
        '<text x="' + (slLeft + 30 + baseLen) + '" y="' + (slTop + 22) + '" fill="#1d4ed8" font-size="12" font-weight="700">SR = ' + fmt(sr, 1) + " В/нс</text>" +
        '<text x="' + (slLeft + 250 + tShiftPx) + '" y="' + (slBot + 34) + '" fill="#dc2626" font-size="12">Сдвиг момента пересечения от шума V_шума = ' + fmt(vnMV, 0) + " мВ: Δt = V_шума/SR = " + fmt(dtNs, 3) + " нс (" + fmt(dtPs, 1) + " пс)</text>" +
        "</svg>";
      setHTML(mount.querySelector('[data-role="svgSr"]'), svgSr);
    }
    bindFields(mount, update);
    update();
  }

  /* ===================================================================
   * 8. saturn (Chapter 10): calibrated Via Properties model matching JPG 27 defaults
   * =================================================================== */
  const SAT_L_CAL = 1.3262463592179675e-09; // H (internal calibrated inductance so defaults display exact screen values)
  const SAT_C_CAL = 4.0213164067868713e-13; // F (internal calibrated capacitance -> 0.4021 pF displayed)
  const SAT_LN0 = Math.log(20 / 6);         // ln(b/r_wall) at defaults (ref/2 = 20 mil, D/2 + t = 6 mil)

  function mountSaturn(mount) {
    mount.innerHTML =
      '<div class="p-note small muted" style="margin-bottom:8px"><b>Saturn PCB Design, Inc. - PCB Toolkit V8.45 — вкладка Via Properties</b> · Units: Imperial (mils) · IPC-2152 with modifiers mode</div>' +
      '<div class="w-controls">' +
      '<div class="w-ctrl"><label><span>Via Hole Diameter (mils) — сверло D</span></label><input type="number" data-field="hole" aria-label="Via Hole Diameter mils" min="1" max="80" step="1" value="10"></div>' +
      '<div class="w-ctrl"><label><span>Internal Pad Diameter (mils) — пэд</span></label><input type="number" data-field="pad" aria-label="Internal Pad Diameter mils" min="1" max="120" step="1" value="20"></div>' +
      '<div class="w-ctrl"><label><span>Ref Plane Opening Diam (mils) — антипад</span></label><input type="number" data-field="ref" aria-label="Ref Plane Opening Diam mils" min="1" max="200" step="1" value="40"></div>' +
      '<div class="w-ctrl"><label><span>Via Height (mils) — высота H</span></label><input type="number" data-field="h" aria-label="Via Height mils" min="1" max="500" step="1" value="62"></div>' +
      '<div class="w-ctrl"><label><span>Via Plating Thickness (mils) — толщина меди t</span></label><input type="number" data-field="t" aria-label="Via Plating Thickness mils" min="0.1" max="10" step="0.1" value="1"></div>' +
      '<div class="w-ctrl"><label><span>Temp Rise (°C) — заданный прирост ΔT</span></label><input type="number" data-field="dt" aria-label="Temp Rise °C" min="1" max="150" step="1" value="20"></div>' +
      '<div class="w-ctrl"><label><span>Ambient Temp (°C) — окружение</span></label><input type="number" data-field="ta" aria-label="Ambient Temp °C" min="-40" max="120" step="1" value="22"></div>' +
      '<div class="w-ctrl"><label><span>Via Count (штук) — параллельные переходы</span></label><input type="number" data-field="cnt" aria-label="Via Count" min="1" max="200" step="1" value="10"></div>' +
      "</div>" +
      '<div class="tc-row" style="margin-bottom:10px"><button type="button" class="btn btn-primary btn-sm" data-role="reset">Сбросить на числа кадра JPG 27</button>' +
      '<span class="small muted">Substrate Options на кадре (справочно с экрана): Material Selection = FR-4 STD, Er: 4.6, Tg (°C): 130</span></div>' +
      '<div class="mathbox" style="text-align:left"><div class="math-main" style="font-size:13px">Точные формулы: A = π·(D + t)·t = π·(Rвнеш² − Rотв²);  AR = H/D;  U = I·R;  P = I²·R;  J = I/A;  Z = √(L/C);  f_рез = 1/(2π√(LC))</div>' +
      '<div class="math-note"><b>Честная пометка учебной модели и калибровки:</b> оригинальный Saturn берёт токи и тепловые сопротивления из внутренних моделей стандарта IPC-2152. Наш браузерный калькулятор считает геометрию, аспект, Ом и Джоуля по точным формулам, а ток одного перехода, сопротивление (масштаб от R·A/H с температурным коэффициентом меди ~0,39 %/°C), L и C (коаксиальная зависимость от зазора антипада) откалибровал так, чтобы при стартовых полях кадра (10, 20, 40, 62, 1, 20, 22, 10) на экране в окошках получались ровно числа JPG 27.</div></div>' +
      '<div class="w-svg-wrap" data-role="viaSvg"></div>' +
      '<h4 style="margin:14px 0 8px;font-size:14px">Панель «Options» (пересчёт °C → °F как на экране)</h4>' +
      '<div class="w-metrics">' +
      '<div class="w-met"><div class="m-val" data-out="dtF" style="font-size:15px">Temp in (°F) = 36.0</div><div class="m-lbl">ΔF = ΔC·9/5 (без +32, это разница температур!)</div></div>' +
      '<div class="w-met"><div class="m-val" data-out="taF" style="font-size:15px">Temp in (°F) = 71.6</div><div class="m-lbl">F = C·9/5 + 32 для температуры окружения</div></div>' +
      "</div>" +
      '<h4 style="margin:14px 0 8px;font-size:14px">Девять больших окошек результатов Saturn (как на JPG 27)</h4>' +
      '<div class="w-metrics" style="grid-template-columns:repeat(auto-fit,minmax(215px,1fr))">' +
      '<div class="w-met" style="background:#111827;border-color:#334155"><div class="m-val" data-out="cap" style="color:#fff;font-size:19px">0.4021 pF</div><div class="m-lbl" style="color:#cbd5e1">Via Capacitance (pF)</div></div>' +
      '<div class="w-met" style="background:#111827;border-color:#334155"><div class="m-val" data-out="r" style="color:#fff;font-size:19px">0.00153 Ohms</div><div class="m-lbl" style="color:#cbd5e1">Via DC Resistance (Ohms)</div></div>' +
      '<div class="w-met" style="background:#111827;border-color:#334155"><div class="m-val" data-out="pW" style="color:#fff;font-size:19px">0.00599 Watts</div><div class="m-lbl" style="color:#cbd5e1">Power Dissipation (Watts)</div></div>' +
      '<div class="w-met" style="background:#111827;border-color:#334155"><div class="m-val" data-out="ind" style="color:#fff;font-size:19px">1.3262 nH</div><div class="m-lbl" style="color:#cbd5e1">Via Inductance (nH)</div></div>' +
      '<div class="w-met" style="background:#111827;border-color:#334155"><div class="m-val" data-out="fRes" style="color:#fff;font-size:19px">6891.661 MHz</div><div class="m-lbl" style="color:#cbd5e1">Resonant Frequency (MHz)</div></div>' +
      '<div class="w-met" style="background:#111827;border-color:#334155"><div class="m-val" data-out="area" style="color:#fff;font-size:19px">34.56 Sq.mils</div><div class="m-lbl" style="color:#cbd5e1">Conductor Cross Section (Sq.mils)</div></div>' +
      '<div class="w-met" style="background:#111827;border-color:#334155"><div class="m-val" data-out="zImp" style="color:#fff;font-size:19px">57.429 Ohms</div><div class="m-lbl" style="color:#cbd5e1">Via Impedance (Ohms)</div></div>' +
      '<div class="w-met" style="background:#111827;border-color:#334155"><div class="m-val" data-out="step" style="color:#fff;font-size:19px">25.4032 ps</div><div class="m-lbl" style="color:#cbd5e1">Step Response (ps)</div></div>' +
      '<div class="w-met" style="background:#111827;border-color:#334155"><div class="m-val" data-out="cur" style="color:#fff;font-size:19px">1.9785 Amps</div><div class="m-lbl" style="color:#cbd5e1">Via Current (Amps)</div></div>' +
      "</div>" +
      '<h4 style="margin:14px 0 8px;font-size:14px">Блок Information и тепловые строки</h4>' +
      '<div class="w-metrics">' +
      '<div class="w-met"><div class="m-val" data-out="pDbm">7.7739 dBm</div><div class="m-lbl">Power Dissipation (dBm)</div></div>' +
      '<div class="w-met"><div class="m-val" data-out="ar">6.20:1</div><div class="m-lbl">Aspect Ratio</div></div>' +
      '<div class="w-met"><div class="m-val" data-out="j">0.0573 A/mil2</div><div class="m-lbl">J = I/A (A/mil²)</div></div>' +
      '<div class="w-met"><div class="m-val" data-out="viaT">107.6°F</div><div class="m-lbl">Via Temperature (также T в °C)</div></div>' +
      '<div class="w-met"><div class="m-val" data-out="rth1">179.3 °C/W</div><div class="m-lbl">Via Thermal Resistance</div></div>' +
      '<div class="w-met"><div class="m-val" data-out="cntTxt">10</div><div class="m-lbl">Via Count</div></div>' +
      '<div class="w-met"><div class="m-val" data-out="rthG">17.9 °C/W per via</div><div class="m-lbl">Строка кадра «… °C/W per via» (в скобке — честный смысл ниже)</div></div>' +
      '<div class="w-met"><div class="m-val" data-out="vDrop">3.0273 mV</div><div class="m-lbl">Via Voltage Drop</div></div>' +
      "</div>" +
      '<p class="small muted" data-role="noteRth"></p>' +
      '<div class="w-status ok" data-role="status"></div>';

    const fieldsDef = { hole: 10, pad: 20, ref: 40, h: 62, t: 1, dt: 20, ta: 22, cnt: 10 };
    function out(k) { return mount.querySelector('[data-out="' + k + '"]'); }
    function num(f) {
      const el = mount.querySelector('input[data-field="' + f + '"]');
      const v = el ? parseFloat(el.value) : NaN;
      return isNaN(v) ? fieldsDef[f] : v;
    }

    function update() {
      const D = Math.max(0.05, num("hole"));
      const pad = Math.max(0, num("pad"));
      const ref = Math.max(0, num("ref"));
      const H = Math.max(0.1, num("h"));
      const t = Math.max(0.01, num("t"));
      const dtC = Math.max(0.01, num("dt"));
      const taC = num("ta");
      const cnt = Math.max(1, Math.round(num("cnt")));

      const A = Math.PI * (D + t) * t;            // Sq.mils (= π·(R_out² − R_in²) with R_in=D/2, R_out=D/2+t)
      const A0 = Math.PI * 11;                    // exact reference area for D0=10, t0=1
      const ar = H / D;

      // Resistance: calibrated internal DC resistance at T_cond = 42°C (22+20), scaled by R ∝ H/A and copper TCR
      const alphaCu = 0.00393;                    // ~0.393% per °C
      const tCond = taC + dtC;                    // conductor temperature in °C (at default = 42 °C)
      const kT = Math.max(0.1, 1 + alphaCu * (tCond - 42));
      const R = 0.001530076 * (H / 62) * (A0 / A) * kT;

      // Single via current model (physical scaling from cross-section A and allowed ΔT, length moderation) calibrated to 1.9785 A at default
      const I = 1.9785 * Math.sqrt((A / A0) * (dtC / 20)) * Math.pow(H / 62, -0.25);
      const vDropMV = I * R * 1000;
      const pW = I * I * R;
      const pDbm = 10 * Math.log10(Math.max(1e-12, pW * 1000));

      // Temperature conversions exactly from °C formulas
      const taF = taC * 1.8 + 32;
      const dtF = dtC * 1.8;
      const viaTC = tCond;
      const viaTF = tCond * 1.8 + 32;

      // Thermal resistance: Rth_1 ∝ H/A, calibrated to 179.3 °C/W at defaults; group of cnt parallel vias = Rth_1 / cnt
      const rth1 = 179.3 * (A0 / A) * (H / 62);
      const rthG = rth1 / cnt;

      const J = I / A;                            // A/mil²

      // L and C model from coaxial geometry of barrel inside reference-plane opening
      const rWall = D / 2 + t;                    // outer radius of copper barrel in model (mil) — defaults 6 mil
      const b = ref / 2;                          // radius of Ref Plane Opening (mil) — defaults 20 mil
      let lr = Math.log(Math.max(1.01, b) / Math.max(0.05, rWall));
      if (!isFinite(lr) || lr <= 0.0001) lr = 0.0001;
      const L = SAT_L_CAL * (H / 62) * Math.pow(lr / SAT_LN0, 0.25);
      const C = SAT_C_CAL * (H / 62) * (SAT_LN0 / lr);
      const fResMHz = 1 / (2 * Math.PI * Math.sqrt(L * C)) / 1e6;
      const zImp = Math.sqrt(L / C);
      const stepPs = 1.1 * Math.sqrt(L * C) * 1e12;

      // Write exact strings into fields
      setText(out("dtF"), "Temp in (°F) = " + fx(dtF, 1));
      setText(out("taF"), "Temp in (°F) = " + fx(taF, 1));

      setText(out("cap"), fx(C * 1e12, 4) + " pF");
      setText(out("r"), fx(R, 5) + " Ohms");
      setText(out("pW"), fx(pW, 5) + " Watts");
      setText(out("ind"), fx(L * 1e9, 4) + " nH");
      setText(out("fRes"), fx(fResMHz, 3) + " MHz");
      setText(out("area"), fx(A, 2) + " Sq.mils");
      setText(out("zImp"), fx(zImp, 3) + " Ohms");
      setText(out("step"), fx(stepPs, 4) + " ps");
      setText(out("cur"), fx(I, 4) + " Amps");

      setText(out("pDbm"), fx(pDbm, 4) + " dBm");
      setText(out("ar"), fx(ar, 2) + ":1");
      setText(out("j"), fx(J, 4) + " A/mil2");
      setText(out("viaT"), fx(viaTF, 1) + "°F");
      setText(out("rth1"), fx(rth1, 1) + " °C/W");
      setText(out("cntTxt"), String(cnt));
      setText(out("rthG"), fx(rthG, 1) + " °C/W per via");
      setText(out("vDrop"), fx(vDropMV, 4) + " mV");

      setText(mount.querySelector('[data-role="noteRth"]'),
        "Честная сноска про строку «" + fx(rthG, 1) + " °C/W per via»: на самом кадре JPG 27 вторая ячейка подписана словами «per via», но арифметически в ней стоит 179,3 / 10 = 17,93 ≈ 17,9 °C/W. По физике параллельного теплового отвода это сопротивление всей группы из N параллельных переходов (R_т группы = R_т одного / N); у одного отдельного via сопротивление не делится на N. Конечная температура проводника в °C: Via Temperature = " + fmt(viaTC, 1) + " °C (" + fmt(taC, 1) + " °C + ΔT " + fmt(dtC, 1) + " °C) = " + fx(viaTF, 1) + " °F.");

      // Visual top & cross-section drawing
      const padRpx = Math.min(86, Math.max(12, pad * 1.5));
      const holeRpx = Math.min(76, Math.max(4, (D / Math.max(1, pad)) * padRpx));
      const refRpx = Math.max(holeRpx + 3, Math.min(112, (ref / Math.max(1, pad)) * padRpx));
      const cx = 165, cy = 114;
      const xSec = 390, wCu = 240;
      const hPx = Math.min(134, Math.max(28, (H / 62) * 110));
      const wallW = Math.max(2.5, Math.min(18, (t / Math.max(1, D)) * 14 + 2));
      const hHolePx = Math.max(12, Math.min(110, D * 1.7));
      const bCenter = xSec + wCu / 2;
      const leftX = bCenter - hHolePx / 2 - wallW;
      const rightX = bCenter + hHolePx / 2;
      const bX = xSec + wCu + 18;
      const sv =
        '<svg viewBox="0 0 880 252" style="width:100%;height:auto;display:block;background:#f8fafc" role="img" aria-label="Схема переходного отверстия вида сверху и в разрезе">' +
        // Left: top view (all circles stay inside x:40..290, y:32..200)
        '<circle cx="' + cx + '" cy="' + cy + '" r="' + fx(Math.min(84, refRpx + 26), 1) + '" fill="#16a34a" opacity="0.4"/>' +
        '<circle cx="' + cx + '" cy="' + cy + '" r="' + fx(Math.min(80, refRpx + 8), 1) + '" fill="#f8fafc"/>' +
        '<circle cx="' + cx + '" cy="' + cy + '" r="' + fx(refRpx, 1) + '" fill="none" stroke="#15803d" stroke-width="1.5" stroke-dasharray="4,3"/>' +
        '<circle cx="' + cx + '" cy="' + cy + '" r="' + fx(Math.min(refRpx - 1, padRpx), 1) + '" fill="#cbd5e1" stroke="#475569" stroke-width="1.3"/>' +
        '<circle cx="' + cx + '" cy="' + cy + '" r="' + fx(holeRpx, 1) + '" fill="#1e40af"/>' +
        '<circle cx="' + cx + '" cy="' + cy + '" r="' + fx(Math.max(1, holeRpx * 0.62), 1) + '" fill="#f8fafc"/>' +
        '<text x="' + cx + '" y="22" text-anchor="middle" fill="#0f172a" font-size="12" font-weight="700">Вид сверху (схематично)</text>' +
        '<text x="' + cx + '" y="225" text-anchor="middle" fill="#475569" font-size="11">Пэд Ø ' + fmt(pad, 1) + ' · Отверстие Ø ' + fmt(D, 1) + '</text>' +
        '<text x="' + cx + '" y="241" text-anchor="middle" fill="#15803d" font-size="10.5">Антипад Ref Plane Ø ' + fmt(ref, 1) + ' mil (штрих)</text>' +
        // Right: cross-section
        '<text x="' + (xSec + wCu / 2) + '" y="22" text-anchor="middle" fill="#0f172a" font-size="12" font-weight="700">Разрез стека: медные слои (зелёные) и Ref Plane (красный)</text>' +
        (function () {
          const yTopS = 38, yBotS = yTopS + hPx;
          let s = '<rect x="' + xSec + '" y="' + yTopS + '" width="' + wCu + '" height="' + hPx + '" fill="#ecfdf5"/>';
          for (let k = 0; k <= 6; k++) {
            const yy = yTopS + (hPx * k / 6);
            s += '<rect x="' + xSec + '" y="' + (yy - 2) + '" width="' + wCu + '" height="4" fill="#16a34a"/>';
          }
          s += '<rect x="' + xSec + '" y="' + (yBotS + 4) + '" width="' + wCu + '" height="8" rx="2" fill="#dc2626"/>';
          // clearance holes (non-plated voids) around barrel through inner planes omitted visually by barrel on top
          s += '<rect x="' + leftX + '" y="' + yTopS + '" width="' + wallW + '" height="' + hPx + '" fill="#1e3a8a"/>';
          s += '<rect x="' + rightX + '" y="' + yTopS + '" width="' + wallW + '" height="' + hPx + '" fill="#1e3a8a"/>';
          s += '<rect x="' + leftX + '" y="' + (yTopS - 5) + '" width="' + (rightX + wallW - leftX) + '" height="5" fill="#64748b"/>';
          // Height dimension line outside layers on the right with light background halo for text
          const midY = (yTopS + yBotS) / 2;
          s += '<line x1="' + bX + '" y1="' + yTopS + '" x2="' + bX + '" y2="' + yBotS + '" stroke="#7c3aed" stroke-width="1.6"/>';
          s += '<line x1="' + (bX - 4) + '" y1="' + yTopS + '" x2="' + (bX + 4) + '" y2="' + yTopS + '" stroke="#7c3aed" stroke-width="1.6"/>';
          s += '<line x1="' + (bX - 4) + '" y1="' + yBotS + '" x2="' + (bX + 4) + '" y2="' + yBotS + '" stroke="#7c3aed" stroke-width="1.6"/>';
          s += '<rect x="' + (bX + 8) + '" y="' + (midY - 11) + '" width="126" height="22" rx="4" fill="#f8fafc"/>';
          s += '<text x="' + (bX + 12) + '" y="' + (midY + 4) + '" fill="#5b21b6" font-size="11.5" font-weight="700">H = ' + fmt(H, 1) + ' mil</text>';
          s += '<text x="' + (xSec + wCu + 112) + '" y="' + (yBotS + 12) + '" text-anchor="middle" fill="#b91c1c" font-size="10">Ref Plane</text>';
          return s;
        })() +
        '<text x="' + (xSec + wCu / 2) + '" y="225" text-anchor="middle" fill="#1e3a8a" font-size="11.5" font-weight="700">Сечение A = ' + fx(A, 2) + ' Sq.mils</text>' +
        '<text x="' + (xSec + wCu / 2) + '" y="241" text-anchor="middle" fill="#334155" font-size="11">R одного перехода = ' + fx(R, 5) + ' Ω</text>' +
        "</svg>";
      setHTML(mount.querySelector('[data-role="viaSvg"]'), sv);

      // Validation for status:
      // 1) Short to plane: Ref Plane Opening Diam <= D + 2*t (outer model diameter from rWall = D/2 + t)
      const outerDiamModel = D + 2 * t;
      const shortOnPlane = ref <= outerDiamModel;
      // 2) No annular ring: pad < hole
      const noPadRing = pad < D;
      // 3) Aspect too high (educational technology orientation > 10:1)
      const arHigh = ar > 10 + 1e-6;

      if (shortOnPlane) {
        setStatus(mount, "bad", "Ошибка: Короткое замыкание на план земли (Q56)! Диаметр просвета в плане <b>Ref Plane Opening Diam = " + fmt(ref, 1) + " mils</b> меньше или равен внешнему диаметру медного ствола модели (<b>D + 2·t = " + fmt(outerDiamModel, 1) + " mils</b>, где внешний радиус ствола R = D/2 + t). Антипад обязан полностью отделять медную трубку перехода от плана земли — увеличьте Ref Plane Opening Diam!");
      } else if (noPadRing) {
        setStatus(mount, "bad", "Ошибка: Нет контактного пэда вокруг отверстия! <b>Internal Pad Diameter = " + fmt(pad, 1) + " mils</b> меньше диаметра сверления <b>Via Hole Diameter = " + fmt(D, 1) + " mils</b> — вокруг отверстия не остаётся кольцевой медной манжеты (annular ring) для пайки и крепления!");
      } else if (arHigh) {
        setStatus(mount, "bad", "Ошибка: Учебный предел технологичности перехода превышен: <b>Aspect Ratio = H/D = " + fmt(H, 1) + "/" + fmt(D, 1) + " = " + fx(ar, 2) + ":1</b> больше учебного ориентира <b>10:1</b> (пометка: 10:1 — наш ориентир серийного риска, а не напечатанный на JPG 27 паспорт завода!). В такой глубокой узкой «соломинке» сложно равномерно нанести медь. Увеличьте диаметр отверстия Via Hole Diameter или уменьшите Via Height.");
      } else {
        setStatus(mount, "ok", "OK: Геометрия перехода в рабочем диапазоне модели: аспект <b>Aspect Ratio = " + fx(ar, 2) + ":1</b> (учебный ориентир ≤ 10:1 соблюдён), зазор антипада " + fmt(ref, 1) + " mils отделяет ствол от плана земли, кольцевая манжета пэда по радиусу ≈ " + fmt((pad - D) / 2, 2) + " mils. Ток одного перехода в учебной модели: <b>" + fx(I, 4) + " А</b> (≈ " + fmt(I, 2) + " А), нагрев при ΔT = " + fmt(dtC, 1) + " °C над окружением " + fmt(taC, 1) + " °C.");
      }
    }

    const resetBtn = mount.querySelector('[data-role="reset"]');
    resetBtn.addEventListener("click", function () {
      Object.keys(fieldsDef).forEach(function (k) {
        const el = mount.querySelector('input[data-field="' + k + '"]');
        if (el) el.value = String(fieldsDef[k]);
      });
      update();
    });
    bindFields(mount, update);
    update();
  }

  const WIDGETS = {
    powertree: mountPowerTree,
    ldo: mountLdo,
    buck: mountBuck,
    psrr: mountPsrr,
    ferrite: mountFerrite,
    mic68200: mountMic68200,
    clock: mountClock,
    saturn: mountSaturn
  };

  window.WIDGETS = WIDGETS;

  window.mountWidgets = function (root) {
    const scope = root || document;
    const list = [];
    if (scope.nodeType === 1 && scope.matches && scope.matches('.w-mount[data-widget]')) {
      list.push(scope);
    }
    if (scope.querySelectorAll) {
      scope.querySelectorAll('.w-mount[data-widget]').forEach(function (m) {
        list.push(m);
      });
    }
    let mountedCount = 0;
    list.forEach(function (m) {
      if (m.getAttribute("data-w-mounted") === "1") return; // idempotent: never re-mount an already mounted mount!
      const wid = m.getAttribute("data-widget");
      const fn = WIDGETS[wid];
      if (typeof fn !== "function") return;
      m.setAttribute("data-w-mounted", "1");
      fn(m);
      mountedCount++;
    });
    return mountedCount;
  };
})();
