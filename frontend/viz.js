// OASIS chart kit: one way to draw a chart in both front ends (main tool and /sim).
// Follows the dataviz method: thin marks (2 px lines, <= 24 px bars with 4 px rounded tips),
// hairline solid grid, one y-axis, a legend for two or more series plus sparing direct labels
// at the line ends, and a hover layer on every chart (crosshair + tooltip on lines, per-bar
// tooltip on bars). Colours are roles from viz.css (--viz-s1..s8 in fixed order, context grey,
// status red for the limit and the power cut), so light and dark themes swap in one place.
//
//   Viz.line(el, opts) -> { setCursor(i) }   draw into el at its width (main tool)
//   Viz.bars(el, opts)                        columns into el
//   Viz.lineMarkup(opts) / Viz.barsMarkup(opts) -> { svg, legend, X, W, H, L, R, g, attrs }
//        markup at a fixed viewBox width (opts.w) for string templates (/sim); call
//        Viz.hydrate(root) after the template is on the page to add the hover layer.
//   Viz.legend(items) -> HTML   [{label, color, kind: "line"|"dot"|"band"|"ref"|"play"}]
//   Viz.ticks(lo, hi, n), Viz.slot(i) -> "var(--viz-s{i})"
(function () {
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const S = i => `var(--viz-s${i})`;                 // categorical slot i (1-8), in fixed order, never cycled
  const REG = new Map();                             // markup id -> {kind, parts, o}
  let NEXT = 1;

  function ticks(lo, hi, n = 4) {
    const span = hi - lo || 1, raw = span / n, mag = Math.pow(10, Math.floor(Math.log10(raw)));
    const step = [1, 2, 2.5, 5, 10].map(k => k * mag).find(s => s >= raw) || 10 * mag;
    const out = [];
    for (let v = Math.ceil(lo / step - 1e-9) * step; v <= hi + 1e-9; v += step) out.push(+v.toFixed(10));
    return out;
  }
  const dp = step => step >= 1 ? 0 : step >= 0.1 ? 1 : 2;

  function legend(items) {
    return `<div class="viz-legend">${items.map(it => `<span><i class="k-${it.kind || "line"}" style="${it.color ? (it.kind === "ref" ? `border-top-color:${it.color}` : `background:${it.color}`) : ""}"></i>${esc(it.label)}</span>`).join("")}</div>`;
  }

  function tipAt(tip, box, x, y) {
    const w = tip.offsetWidth, h = tip.offsetHeight, W = box.clientWidth;
    let left = x + 14;
    if (left + w > W) left = x - w - 14;
    tip.style.left = Math.max(0, left) + "px";
    tip.style.top = Math.max(0, y - h / 2) + "px";
  }
  // the element that holds the tooltip: the chart's own box, positioned
  function tipBox(svg) {
    const box = svg.parentElement;
    box.classList.add("viz");
    let tip = box.querySelector(":scope > .viz-tip");
    if (!tip) { tip = document.createElement("div"); tip.className = "viz-tip"; tip.setAttribute("role", "status"); box.appendChild(tip); }
    return { box, tip };
  }

  // ------------------------------------------------------------------ line chart
  // opts: series [{label, short, values, color (css), context, dim, area, fmt, endLabel}]
  //       h (px), lo / hi (y range; default from the data), unit ("°C"), digits, yDigits, yFmt, yTicks
  //       refs [{value, label, inPlot}] (status lines: the safe limit; named in the legend)
  //       bands [[from, to]] (power cut, by index, inclusive), xTicks [{at, label, center}], xGrid [index]
  //       xLabel(i) (tooltip title), tipNote(i), cursor (index), onScrub(i), endLabels, legend,
  //       extraLegend [legend items], L / R (fixed margins), aria
  function lineParts(o, W) {
    const series = o.series.filter(s => s && s.values && s.values.length);
    const n = Math.max(...series.map(s => s.values.length));
    const vals = series.flatMap(s => s.values).filter(v => v !== null && isFinite(v)).concat((o.refs || []).map(r => r.value));
    let lo = o.lo ?? Math.min(...vals), hi = o.hi ?? Math.max(...vals);
    if (o.lo === undefined || o.hi === undefined) { const pad = (hi - lo) * 0.06 || 1; if (o.lo === undefined) lo -= pad; if (o.hi === undefined) hi += pad; }
    let tk = ticks(lo, hi, o.yTicks || 4);
    const step = tk.length > 1 ? tk[1] - tk[0] : 1;               // automatic ends snap out to whole ticks
    if (o.lo === undefined) lo = Math.floor(lo / step + 1e-9) * step;
    if (o.hi === undefined) hi = Math.ceil(hi / step - 1e-9) * step;
    tk = ticks(lo, hi, o.yTicks || 4);
    const yd = o.yDigits ?? dp(tk.length > 1 ? tk[1] - tk[0] : 1);
    const yFmt = o.yFmt || (v => v.toFixed(yd));
    const H = o.h || 160, T = 8, B = o.xTicks ? 22 : 8;
    const L = o.L ?? 10 + Math.max(...tk.map(v => yFmt(v).length)) * 6.6;   // fixed L / R keep a chart aligned with a strip above it
    const ends = (o.endLabels ?? series.length <= 4) && series.some(s => s.endLabel !== false);
    const R = o.R ?? (ends ? Math.min(140, 16 + Math.max(...series.map(s => (s.short || s.label).length)) * 6.2) : 10);
    const pw = W - L - R, ph = H - T - B;
    const x = i => L + (i + 0.5) / n * pw;
    const y = v => T + (hi - Math.max(lo, Math.min(hi, v))) / (hi - lo) * ph;
    let g = "";
    const cw = pw / n;
    for (const [a, b] of o.bands || []) g += `<rect class="v-band" x="${(x(a) - cw / 2).toFixed(1)}" y="${T}" width="${Math.max(1.5, (b - a + 1) * cw).toFixed(1)}" height="${ph}"/>`;
    for (const v of tk) g += `<line class="v-grid" x1="${L}" x2="${W - R}" y1="${y(v).toFixed(1)}" y2="${y(v).toFixed(1)}"/><text x="${L - 6}" y="${(y(v) + 3.5).toFixed(1)}" text-anchor="end">${esc(yFmt(v))}</text>`;
    for (const i of o.xGrid || []) g += `<line class="v-grid" x1="${(L + i / n * pw).toFixed(1)}" x2="${(L + i / n * pw).toFixed(1)}" y1="${T}" y2="${H - B}"/>`;
    g += `<line class="v-axis" x1="${L}" x2="${W - R}" y1="${H - B}" y2="${H - B}"/>`;
    for (const t of o.xTicks || []) g += `<text x="${(L + t.at / n * pw + (t.center ? 0 : 4)).toFixed(1)}" y="${H - 7}" text-anchor="${t.center ? "middle" : "start"}">${esc(t.label)}</text>`;
    for (const r of o.refs || []) {
      g += `<line class="v-ref${r.status ? " " + r.status : ""}" x1="${L}" x2="${W - R}" y1="${y(r.value).toFixed(1)}" y2="${y(r.value).toFixed(1)}"/>`;
      if (r.label && r.inPlot) g += `<text x="${W - R - 4}" y="${(y(r.value) - 5).toFixed(1)}" text-anchor="end" style="fill:var(--viz-text)">${esc(r.label)}</text>`;
    }
    const path = vs => { let d = "", pen = false; vs.forEach((v, i) => { if (v === null || !isFinite(v)) { pen = false; return; } d += `${pen ? "L" : "M"}${x(i).toFixed(1)},${y(v).toFixed(1)}`; pen = true; }); return d; };
    for (const s of series) {
      if (s.area) g += `<path class="v-area" style="fill:${s.color}" d="${path(s.values)}L${x(s.values.length - 1).toFixed(1)},${y(lo)}L${x(0).toFixed(1)},${y(lo)}Z"/>`;
      g += `<path class="v-line${s.context ? " context" : ""}${s.dim ? " dim" : ""}" style="stroke:${s.color}" d="${path(s.values)}"/>`;
    }
    // direct labels at the line ends; dropped when two would collide (the legend carries identity)
    if (ends) {
      const lab = series.filter(s => s.endLabel !== false).map(s => { const k = s.values.length - 1; return { s, y: y(s.values[k]) }; }).sort((a, b) => a.y - b.y);
      if (lab.every((l, i) => !i || l.y - lab[i - 1].y >= 12))
        g += lab.map(l => `<text class="v-end" x="${W - R + 6}" y="${(l.y + 4).toFixed(1)}">${esc(l.s.short || l.s.label)}</text>`).join("");
    }
    g += `<line class="v-play" x1="0" x2="0" y1="${T - 2}" y2="${H - B}" visibility="hidden"/>`;
    g += `<g class="v-hov" visibility="hidden"><line class="v-hover" x1="0" x2="0" y1="${T}" y2="${H - B}"/>${series.map(s => `<circle class="v-dot" r="4" style="fill:${s.color}"/>`).join("")}</g>`;
    g += `<rect class="v-hit${o.onScrub ? " scrub" : ""}" x="${L}" y="${T}" width="${pw}" height="${ph}"/>`;
    // reference lines (the safe limit) are named in the legend, not over the data
    const refKeys = (o.refs || []).filter(r => r.label && !r.inPlot).map(r => ({ label: r.label, kind: "ref", color: r.status === "serious" ? "var(--viz-serious)" : "" }));
    const showLegend = o.legend ?? (series.length >= 2 || (o.extraLegend || []).length + refKeys.length > 0);
    const leg = showLegend ? legend(series.map(s => ({ label: s.label, color: s.color })).concat(refKeys, o.extraLegend || [])) : "";
    return { g, leg, series, n, x, y, L, R, T, B, H, W, pw, ph };
  }

  function attachLine(svg, P, o) {
    const { box, tip } = tipBox(svg);
    const hit = svg.querySelector(".v-hit"), hov = svg.querySelector(".v-hov"), play = svg.querySelector(".v-play");
    const dots = hov.querySelectorAll("circle"), hl = hov.querySelector("line");
    const fmt = (s, v) => v === null || v === undefined || !isFinite(v) ? "–" : s.fmt ? s.fmt(v) : `${v.toFixed(o.digits ?? 1)}${o.unit ? " " + o.unit : ""}`;
    const at = e => { const r = svg.getBoundingClientRect(); const px = (e.clientX - r.left) * (P.W / r.width); return Math.max(0, Math.min(P.n - 1, Math.floor((px - P.L) / P.pw * P.n))); };
    const show = (i, e) => {
      const xi = P.x(i);
      hl.setAttribute("x1", xi); hl.setAttribute("x2", xi);
      P.series.forEach((s, k) => { const v = s.values[i]; dots[k].setAttribute("cx", xi); dots[k].setAttribute("cy", v === null || v === undefined || !isFinite(v) ? -99 : P.y(v)); });
      hov.setAttribute("visibility", "visible");
      tip.innerHTML = `<b>${esc(o.xLabel ? o.xLabel(i) : "#" + i)}</b>${P.series.map(s => `<div class="r"><span><i style="background:${s.color}"></i>${esc(s.label)}</span><em>${esc(fmt(s, s.values[i]))}</em></div>`).join("")}${o.tipNote && o.tipNote(i) ? `<div class="note">${esc(o.tipNote(i))}</div>` : ""}`;
      tip.classList.add("on");
      const r = svg.getBoundingClientRect(), b = box.getBoundingClientRect();
      tipAt(tip, box, xi * r.width / P.W + r.left - b.left, e.clientY - b.top);
    };
    hit.addEventListener("pointermove", e => { const i = at(e); show(i, e); if (o.onScrub && e.buttons === 1) o.onScrub(i); });
    hit.addEventListener("pointerleave", () => { hov.setAttribute("visibility", "hidden"); tip.classList.remove("on"); });
    if (o.onScrub) hit.addEventListener("pointerdown", e => { hit.setPointerCapture(e.pointerId); o.onScrub(at(e)); });
    const api = {
      setCursor(i) {
        if (i === null || i === undefined) { play.setAttribute("visibility", "hidden"); return; }
        play.setAttribute("x1", P.x(i)); play.setAttribute("x2", P.x(i)); play.setAttribute("visibility", "visible");
      },
      x: P.x, y: P.y, L: P.L, R: P.R, W: P.W, H: P.H,
    };
    if (o.cursor !== undefined && o.cursor !== null) api.setCursor(o.cursor);
    box._viz = api;
    return api;
  }

  function line(el, o) {
    if (!el) return null;
    const W = Math.floor(el.clientWidth);
    if (!W) return null;
    const P = lineParts(o, W);
    el.classList.add("viz");
    el.innerHTML = `${P.leg}<svg viewBox="0 0 ${W} ${P.H}" width="${W}" height="${P.H}" role="img" aria-label="${esc(o.aria || P.series.map(s => s.label).join(", "))}">${P.g}</svg>`;
    return attachLine(el.querySelector("svg"), P, o);
  }

  function lineMarkup(o) {
    const W = o.w || 1000, P = lineParts(o, W), id = NEXT++;
    REG.set(id, { kind: "line", P, o });
    const attrs = `data-viz="${id}"`;
    return { g: P.g, legend: P.leg, attrs, X: P.x, Y: P.y, W, H: P.H, L: P.L, R: P.R,
             svg: `<svg class="viz-svg" ${attrs} viewBox="0 0 ${W} ${P.H}" role="img" aria-label="${esc(o.aria || P.series.map(s => s.label).join(", "))}">${P.g}</svg>` };
  }

  // ------------------------------------------------------------------ columns
  // opts: items [{label, value, color, title [lines], dim, valueLabel}], h, lo (0), hi, unit, digits,
  //       valueName, yFmt, valueLabels: "picked" | "all-if-fit", picked, refs, caption, xLabels, onPick(i)
  function barsParts(o, W) {
    const it = o.items, n = it.length;
    const lo = o.lo ?? 0, hi = o.hi ?? Math.max(...it.map(d => d.value), ...(o.refs || []).map(r => r.value)) * 1.08;
    const tk = ticks(lo, hi, o.yTicks || 4).filter(v => v <= hi + 1e-9);
    const yFmt = o.yFmt || (v => v.toFixed(dp(tk.length > 1 ? tk[1] - tk[0] : 1)));
    const H = o.h || 150, T = 14, B = o.caption || o.xLabels ? 22 : 8;
    const L = o.L ?? 10 + Math.max(...tk.map(v => yFmt(v).length)) * 6.6, R = o.R ?? 8;
    const pw = W - L - R, ph = H - T - B, slot = pw / n, bw = Math.max(2, Math.min(24, slot - 2));
    const y = v => T + (1 - (Math.max(lo, Math.min(hi, v)) - lo) / (hi - lo)) * ph;
    let g = "";
    for (const v of tk) g += `<line class="v-grid" x1="${L}" x2="${W - R}" y1="${y(v).toFixed(1)}" y2="${y(v).toFixed(1)}"/><text x="${L - 6}" y="${(y(v) + 3.5).toFixed(1)}" text-anchor="end">${esc(yFmt(v))}</text>`;
    it.forEach((d, i) => {
      const cx = L + (i + 0.5) * slot, top = y(d.value), base = y(lo), h = Math.max(0, base - top), r = Math.min(4, h, bw / 2);
      const x0 = cx - bw / 2;
      const p = `M${x0.toFixed(1)},${base.toFixed(1)}V${(top + r).toFixed(1)}Q${x0.toFixed(1)},${top.toFixed(1)} ${(x0 + r).toFixed(1)},${top.toFixed(1)}H${(x0 + bw - r).toFixed(1)}Q${(x0 + bw).toFixed(1)},${top.toFixed(1)} ${(x0 + bw).toFixed(1)},${(top + r).toFixed(1)}V${base.toFixed(1)}Z`;
      g += `<path class="v-bar${d.dim ? " dim" : ""}" data-i="${i}" d="${p}" style="fill:${d.color || S(1)}"/>`;
      if (d.ring) g += `<path d="${p}" style="fill:none;stroke:var(--viz-playhead);stroke-width:2"/>`;
      const lab = o.valueLabels === "all-if-fit" ? bw >= 18 : o.valueLabels === "picked" ? i === o.picked : false;
      if (lab) g += `<text class="v-val" x="${cx.toFixed(1)}" y="${(top - 4).toFixed(1)}" text-anchor="middle">${esc(d.valueLabel ?? yFmt(d.value))}</text>`;
      if (o.xLabels && (n <= 24 || i % Math.ceil(n / 24) === 0)) g += `<text x="${cx.toFixed(1)}" y="${H - 7}" text-anchor="middle">${esc(d.short ?? d.label)}</text>`;
    });
    for (const r of o.refs || []) g += `<line class="v-ref${r.status ? " " + r.status : ""}" x1="${L}" x2="${W - R}" y1="${y(r.value).toFixed(1)}" y2="${y(r.value).toFixed(1)}"/>${r.label ? `<text x="${W - R - 4}" y="${(y(r.value) - 5).toFixed(1)}" text-anchor="end" style="fill:var(--viz-text)">${esc(r.label)}</text>` : ""}`;
    g += `<line class="v-axis" x1="${L}" x2="${W - R}" y1="${y(lo).toFixed(1)}" y2="${y(lo).toFixed(1)}"/>`;
    if (o.caption) g += `<text x="${L}" y="${H - 7}">${esc(o.caption)}</text>`;
    // hit targets: the whole column slot, taller than the bar
    it.forEach((d, i) => g += `<rect class="v-hit" data-i="${i}" x="${(L + i * slot).toFixed(1)}" y="${T}" width="${slot.toFixed(1)}" height="${ph}" ${o.onPick || d.attrs ? 'style="cursor:pointer"' : ""} ${d.attrs || ""}/>`);
    return { g, it, L, R, T, H, W, slot, y, leg: o.legendItems ? legend(o.legendItems) : "" };
  }

  function attachBars(svg, P, o) {
    const { box, tip } = tipBox(svg);
    svg.querySelectorAll(".v-hit").forEach(h => {
      const i = +h.dataset.i, d = P.it[i];
      h.addEventListener("pointerenter", () => {
        svg.querySelectorAll(".v-bar").forEach(b => b.classList.toggle("dim", +b.dataset.i !== i));
        tip.innerHTML = `<b>${esc(d.label)}</b><div class="r"><span><i style="background:${d.color || S(1)}"></i>${esc(o.valueName || "value")}</span><em>${esc(d.valueLabel ?? (d.value.toFixed(o.digits ?? 0) + (o.unit ? " " + o.unit : "")))}</em></div>${(d.title || []).map(t => `<div class="note">${esc(t)}</div>`).join("")}`;
        tip.classList.add("on");
        const r = svg.getBoundingClientRect(), b = box.getBoundingClientRect(), sx = r.width / P.W;
        tipAt(tip, box, (P.L + (i + 0.5) * P.slot) * sx + r.left - b.left, P.y(d.value) * sx + r.top - b.top);
      });
      h.addEventListener("pointerleave", () => { tip.classList.remove("on"); svg.querySelectorAll(".v-bar").forEach(b => b.classList.toggle("dim", !!P.it[+b.dataset.i].dim)); });
      if (o.onPick) h.addEventListener("click", () => o.onPick(i));
    });
  }

  function bars(el, o) {
    if (!el) return null;
    const W = Math.floor(el.clientWidth);
    if (!W) return null;
    const P = barsParts(o, W);
    el.classList.add("viz");
    el.innerHTML = `${P.leg}<svg viewBox="0 0 ${W} ${P.H}" width="${W}" height="${P.H}" role="img" aria-label="${esc(o.aria || "")}">${P.g}</svg>`;
    attachBars(el.querySelector("svg"), P, o);
    return { y: P.y };
  }

  function barsMarkup(o) {
    const W = o.w || 480, P = barsParts(o, W), id = NEXT++;
    REG.set(id, { kind: "bars", P, o });
    return { legend: P.leg, svg: `<svg class="viz-svg" data-viz="${id}" viewBox="0 0 ${W} ${P.H}" role="img" aria-label="${esc(o.aria || "")}">${P.g}</svg>` };
  }

  // Markup charts, once on the page: redrawn at the width of the box that holds them (so a chart
  // fills its panel at any window width, text staying 11 px; opts.fit === false keeps the viewBox,
  // for charts with extra rows drawn by the caller), then given the hover layer.
  function hydrate(root = document, refit = false) {
    root.querySelectorAll(refit ? "svg[data-viz]" : "svg[data-viz]:not([data-viz-on])").forEach(svg => {
      const r = REG.get(+svg.dataset.viz);
      if (!r) return;
      const W = Math.floor(svg.parentElement.clientWidth);
      if (r.o.fit !== false && W > 40 && W !== r.P.W) {
        r.P = r.kind === "line" ? lineParts(r.o, W) : barsParts(r.o, W);
        svg.innerHTML = r.P.g;
        svg.setAttribute("viewBox", `0 0 ${W} ${r.P.H}`);
        svg.setAttribute("width", W); svg.setAttribute("height", r.P.H);
        svg.removeAttribute("data-viz-on");
      }
      if (svg.hasAttribute("data-viz-on")) return;
      svg.setAttribute("data-viz-on", "1");
      if (r.kind === "line") attachLine(svg, r.P, r.o); else attachBars(svg, r.P, r.o);
    });
    if (REG.size > 400) [...REG.keys()].slice(0, REG.size - 200).forEach(k => { if (!document.querySelector(`svg[data-viz="${k}"]`)) REG.delete(k); });
  }
  let resizeT;
  window.addEventListener("resize", () => { clearTimeout(resizeT); resizeT = setTimeout(() => hydrate(document, true), 150); });

  // markup charts get their hover layer as soon as a template puts them on the page
  let queued = false;
  const watch = () => new MutationObserver(() => {
    if (queued) return;
    queued = true;
    queueMicrotask(() => { queued = false; hydrate(); });
  }).observe(document.body, { childList: true, subtree: true });
  if (document.body) watch(); else document.addEventListener("DOMContentLoaded", watch);

  window.Viz = { line, bars, lineMarkup, barsMarkup, hydrate, legend, ticks, slot: S };
})();
