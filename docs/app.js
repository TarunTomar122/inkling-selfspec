(function () {
  "use strict";
  const D = window.INKLING;
  const $ = (id) => document.getElementById(id) || document.createElement("div");
  const NS = "http://www.w3.org/2000/svg";
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const f1 = (v) => v.toFixed(1);
  const f2 = (v) => v.toFixed(2);
  const pct = (v) => (v * 100).toFixed(1);
  const signed = (v) => (v >= 0 ? "+" : "−") + Math.abs(v).toFixed(1);
  const el = (tag, attrs, parent, text) => {
    const e = document.createElementNS(NS, tag);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    if (text != null) e.textContent = text;
    if (parent) parent.appendChild(e);
    return e;
  };
  const css = (n) => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
  const tip = $("tip");
  function showTip(ev, text) {
    tip.textContent = text;
    tip.style.left = "0px"; tip.style.top = "0px";   // measure at a fixed spot so the auto width cannot shift after placement
    const w = tip.offsetWidth, h = tip.offsetHeight;
    const vw = document.documentElement.clientWidth, vh = window.innerHeight, pad = 8;
    let x = ev.clientX + 14, y = ev.clientY + 16;
    if (x + w > vw - pad) x = vw - pad - w;
    if (y + h > vh - pad) y = ev.clientY - h - 12;      // flip above the pointer near the bottom
    tip.style.left = Math.max(pad, x) + "px";
    tip.style.top = Math.max(pad, Math.min(y, vh - pad - h)) + "px";
    tip.style.opacity = 1;
  }
  const hideTip = () => { tip.style.opacity = 0; };

  /* ---------- theme ---------- */
  const order = ["auto", "light", "dark"];
  let theme = "auto";
  try { theme = localStorage.getItem("theme") || "auto"; } catch (e) {}
  const redraws = [];
  function applyTheme() {
    if (theme === "auto") document.documentElement.removeAttribute("data-theme");
    else document.documentElement.setAttribute("data-theme", theme);
    $("theme").textContent = theme[0].toUpperCase() + theme.slice(1);
    redraws.forEach((f) => f());
  }
  $("theme").addEventListener("click", () => {
    theme = order[(order.indexOf(theme) + 1) % 3];
    try { localStorage.setItem("theme", theme); } catch (e) {}
    applyTheme();
  });
  window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", applyTheme);

  /* ---------- headline ---------- */
  const Q = D.q, C = D.chat, T = D.t300;
  $("s-stock").textContent = Math.round(T.stock_mean_s);
  $("s-router").textContent = Math.round(T.router_mean_s);
  $("s-n").textContent = T.n;
  $("s-x").textContent = f2(T.speedup_x) + "×";
  $("s-saved").textContent = `${pct(T.time_saved)}% less time [${pct(T.time_saved_ci[0])}, ${pct(T.time_saved_ci[1])}]`;
  $("s-acc").textContent = `${T.stock_correct} → ${T.router_correct}`;
  $("s-dacc").textContent = `of ${T.n}; ${signed(T.acc_diff_pp)} pts [${signed(T.acc_diff_ci_pp[0])}, ${signed(T.acc_diff_ci_pp[1])}]`;
  $("s-chat").textContent = `${Math.round(Q.stock_mean_s)} → ${Math.round(Q.router_mean_s)}`;
  $("s-chatx").textContent = `seconds; ${f2(Q.speedup_x)}× on ${Q.n}, ${Q.stock_correct} → ${Q.router_correct} correct`;

  /* ---------- replay ---------- */
  const SPECIAL = /^<\|.*\|>$/;
  function prep(t) {
    const n = t.pieces.length;
    const roundOf = new Array(n), rounds = [];
    for (let i = 0; i < n; i++) {
      if (i === 0 || t.router_ms[i] !== t.router_ms[i - 1]) rounds.push({ t: t.router_ms[i], start: i, c: 0, d: 0, v: 0 });
      const r = rounds[rounds.length - 1];
      r[t.src[i]]++; r.end = i; roundOf[i] = rounds.length - 1;
    }
    const cnt = { c: 0, d: 0, v: 0 };
    for (const ch of t.src) cnt[ch]++;
    return Object.assign({}, t, { n, roundOf, rounds, cnt, endMs: Math.max(t.stock_ms[n - 1], t.router_ms[n - 1]) });
  }
  const ITEMS = D.traces.map(prep);
  let item = ITEMS[0];

  const S = { sim: 0, playing: false, speed: 1, last: 0, raf: 0, started: false };
  const lanes = {
    stock: { out: $("out-stock"), ptr: 0, ms: null, mode: "", pre: "st", done: $("done-stock") },
    router: { out: $("out-router"), ptr: 0, ms: null, mode: "", pre: "rt", done: $("done-router") },
  };

  // picker
  const picker = $("picker");
  ITEMS.forEach((it, k) => {
    const b = document.createElement("button");
    b.type = "button"; b.className = "pick"; b.setAttribute("aria-pressed", String(k === 0));
    b.innerHTML = `<b></b><span></span>`;
    b.querySelector("b").textContent = it.label;
    b.querySelector("span").textContent = `${it.bench} · ${f2(it.stock_total_s / it.router_total_s)}× on this run`;
    b.addEventListener("click", () => {
      picker.querySelectorAll(".pick").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
      load(it, true);
    });
    picker.appendChild(b);
  });

  function load(it, autoplay) {
    item = it;
    $("qtext").textContent = it.question;
    reset();
    drawRace();
    if (autoplay) play();
  }

  function reset() {
    cancelAnimationFrame(S.raf);
    S.sim = 0; S.playing = false;
    for (const k in lanes) {
      const L = lanes[k];
      L.ptr = 0; L.mode = ""; L.out.innerHTML = ""; L.done.textContent = "";
      L.ms = k === "stock" ? item.stock_ms : item.router_ms;
    }
    $("summary").textContent = "";
    $("play").textContent = "Play";
    update(false);
  }

  function appendUpTo(k, L, frag) {
    const ms = L.ms;
    let added = false;
    while (L.ptr < item.n && ms[L.ptr] <= S.sim) {
      const i = L.ptr++;
      const p = item.pieces[i];
      added = true;
      if (SPECIAL.test(p)) {
        if (p.indexOf("content_thinking") >= 0) { L.mode = "th"; frag.appendChild(secLabel("Thinking")); }
        else if (p.indexOf("content_text") >= 0) { L.mode = "an"; frag.appendChild(document.createTextNode("\n")); frag.appendChild(secLabel("Answer")); }
        continue;
      }
      const s = document.createElement("span");
      s.className = "tk" + (L.mode === "th" ? " th" : "") + (k === "router" ? " " + item.src[i] : "") + (S.speed > 0 && !reduced ? " new" : "");
      s.dataset.i = i;
      if (k === "router") s.dataset.r = item.roundOf[i];
      s.textContent = p;
      frag.appendChild(s);
    }
    return added;
  }
  function secLabel(t) { const s = document.createElement("span"); s.className = "sec"; s.textContent = t; const w = document.createDocumentFragment(); w.appendChild(s); w.appendChild(document.createTextNode("\n")); return w; }

  function update(animate) {
    for (const k in lanes) {
      const L = lanes[k];
      const out = L.out;
      const nearBottom = out.scrollHeight - out.scrollTop - out.clientHeight < 48;
      const frag = document.createDocumentFragment();
      if (appendUpTo(k, L, frag)) {
        out.appendChild(frag);
        if (nearBottom || !animate) out.scrollTop = out.scrollHeight;
      }
      const total = L.ms[item.n - 1];
      const fin = L.ptr >= item.n;
      const elapsed = Math.min(S.sim, total) / 1000;
      const fwd = k === "stock" ? L.ptr : (L.ptr ? item.roundOf[L.ptr - 1] + 1 : 0);
      $(L.pre + "-el").textContent = f1(elapsed) + " s";
      $(L.pre + "-n").textContent = L.ptr;
      $(L.pre + "-tps").textContent = elapsed > 0.5 ? f1(L.ptr / elapsed) : "–";
      $(L.pre + "-tpf").textContent = fwd ? f2(L.ptr / fwd) : "–";
      if (fin && !L.done.textContent) L.done.textContent = "Done in " + f1(total / 1000) + " s";
    }
    $("clock").textContent = f1(S.sim / 1000);
    raceProgress();
    if (S.sim >= item.endMs) finish();
  }

  function finish() {
    S.playing = false; cancelAnimationFrame(S.raf);
    $("play").textContent = "Replay";
    const it = item, x = it.stock_total_s / it.router_total_s;
    $("summary").innerHTML =
      `Both runs wrote the same ${it.n} tokens. The normal model took <b>${f1(it.stock_total_s)} s</b>. With loop-1 drafting it took <b>${f1(it.router_total_s)} s</b>, so <b>${f2(x)}× faster</b>. ` +
      `The full model only had to run <b>${it.rounds.length}</b> times instead of <b>${it.n}</b> (${f2(it.n / it.rounds.length)} tokens per run): ` +
      `${it.cnt.d} drafted by loop 1, ${it.cnt.c} copied from earlier text, ${it.cnt.v} written by the full model itself. ` +
      `In the 75-question evaluation this item took ${f1(it.eval.stock_s)} s → ${f1(it.eval.router_s)} s, and it was answered correctly both ways.`;
  }

  function tick(ts) {
    if (!S.playing) return;
    const dt = Math.max(0, ts - S.last);   // full active-playback delta; the anchor resets on resume and tab return
    S.last = ts;
    S.sim = Math.min(item.endMs, S.sim + dt * S.speed);
    update(true);
    if (S.playing) S.raf = requestAnimationFrame(tick);
  }
  function play() {
    S.started = true;
    if (S.sim >= item.endMs) reset();
    if (S.speed === 0) { S.sim = item.endMs; update(false); return; }
    S.playing = true; $("play").textContent = "Pause";
    S.last = performance.now();
    S.raf = requestAnimationFrame(tick);
  }
  function pause() { S.playing = false; cancelAnimationFrame(S.raf); $("play").textContent = "Play"; }
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) { cancelAnimationFrame(S.raf); return; }
    if (S.playing) { S.last = performance.now(); S.raf = requestAnimationFrame(tick); }
  });
  $("play").addEventListener("click", () => (S.playing ? pause() : play()));
  $("restart").addEventListener("click", () => { reset(); play(); });
  $("speed").querySelectorAll("button").forEach((b) => b.addEventListener("click", () => {
    $("speed").querySelectorAll("button").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
    S.speed = Number(b.dataset.speed);
    if (S.speed === 0) { pause(); S.sim = item.endMs; update(false); }
  }));

  // token hover: show the round each router token came from
  let hl = [];
  function clearHl() { hl.forEach((x) => x.classList.remove("hl")); hl = []; }
  function tokenHover(ev, k) {
    const t = ev.target.closest(".tk");
    clearHl();
    if (!t) { hideTip(); return; }
    const i = Number(t.dataset.i);
    if (k === "stock") {
      showTip(ev, `Token ${i + 1} · written at ${f2(item.stock_ms[i] / 1000)} s · one full-model run`);
      return;
    }
    const r = Number(t.dataset.r), R = item.rounds[r];
    lanes.router.out.querySelectorAll(`[data-r="${r}"]`).forEach((x) => { x.classList.add("hl"); hl.push(x); });
    const parts = [];
    if (R.c) parts.push(`${R.c} copied`);
    if (R.d) parts.push(`${R.d} drafted by p1`);
    if (R.v) parts.push(`${R.v} written by the full model`);
    showTip(ev, `Forward ${r + 1} of ${item.rounds.length} · ${f2(R.t / 1000)} s\n${parts.join(" + ")} written in one full-model run`);
  }
  ["stock", "router"].forEach((k) => {
    const out = lanes[k].out;
    out.addEventListener("mousemove", (e) => tokenHover(e, k));
    out.addEventListener("click", (e) => tokenHover(e, k));
    out.addEventListener("mouseleave", () => { clearHl(); hideTip(); });
  });
  tip.style.whiteSpace = "pre-line";

  // race chart: tokens committed vs seconds
  const RW = 640, RH = 150, RM = { l: 44, r: 64, t: 10, b: 26 };
  let raceClip = null, raceNow = null, raceX = null;
  function drawRace() {
    const svg = $("race"); svg.innerHTML = "";
    const it = item, maxT = it.endMs / 1000;
    const x = (s) => RM.l + (s / maxT) * (RW - RM.l - RM.r);
    const y = (n) => RH - RM.b - (n / it.n) * (RH - RM.t - RM.b);
    raceX = x;
    const step = maxT > 30 ? 10 : 5;
    for (let s = 0; s <= maxT + 0.01; s += step) {
      el("line", { x1: x(s), x2: x(s), y1: RM.t, y2: RH - RM.b, stroke: css("--line"), "stroke-width": 1 }, svg);
      el("text", { x: x(s), y: RH - 8, "text-anchor": "middle" }, svg, s + " s");
    }
    el("line", { x1: RM.l, x2: RW - RM.r, y1: y(0), y2: y(0), stroke: css("--line-2") }, svg);
    el("text", { x: RM.l - 6, y: y(it.n) + 4, "text-anchor": "end" }, svg, it.n);
    el("text", { x: RM.l - 6, y: y(0) + 4, "text-anchor": "end" }, svg, "0");
    const defs = el("defs", {}, svg), cp = el("clipPath", { id: "rc" }, defs);
    raceClip = el("rect", { x: 0, y: 0, width: RM.l, height: RH }, cp);
    const g = el("g", { "clip-path": "url(#rc)" }, svg);
    let ds = `M${x(0)},${y(0)}`;
    it.stock_ms.forEach((ms, i) => { ds += `L${x(ms / 1000)},${y(i)}L${x(ms / 1000)},${y(i + 1)}`; });
    el("path", { d: ds, fill: "none", stroke: css("--stock"), "stroke-width": 2, "stroke-linejoin": "round" }, g);
    let dr = `M${x(0)},${y(0)}`;
    it.rounds.forEach((R) => { dr += `L${x(R.t / 1000)},${y(R.start)}L${x(R.t / 1000)},${y(R.end + 1)}`; });
    el("path", { d: dr, fill: "none", stroke: css("--draft"), "stroke-width": 2, "stroke-linejoin": "round" }, g);
    el("text", { x: x(it.router_total_s) + 6, y: y(it.n) + 10, class: "lab" }, g, "With drafting");
    el("text", { x: x(it.stock_total_s) + 6, y: y(it.n) + 10, class: "lab" }, g, "Normal");
    raceNow = el("line", { x1: RM.l, x2: RM.l, y1: RM.t, y2: RH - RM.b, stroke: css("--ink-3"), "stroke-dasharray": "3 3" }, svg);
    el("text", { x: RM.l + 4, y: RM.t + 10 }, svg, "tokens committed");
    raceProgress();
  }
  function raceProgress() {
    if (!raceClip) return;
    const px = raceX(S.sim / 1000);
    raceClip.setAttribute("width", S.sim >= item.endMs ? RW : px);
    raceNow.setAttribute("x1", px); raceNow.setAttribute("x2", px);
  }
  redraws.push(drawRace);

  load(ITEMS[0], false);
  // start the first replay when the panes scroll into view
  if ("IntersectionObserver" in window && !reduced) {
    const io = new IntersectionObserver((es) => {
      if (es.some((e) => e.isIntersecting) && !S.started) { play(); io.disconnect(); }
    }, { threshold: 0.35 });
    io.observe($("lane-router"));
  }

  /* ---------- round diagram ---------- */
  const DG = { mode: "draft", step: 0, timer: 0, playing: !reduced };
  const N_CTX = 5, N_PROP = 6, N_OK = 4;
  const S1 = {
    draft: "Loop 1, with its small adapter, drafts up to 12 tokens. Each takes about 75 ms on an H200, against about 179 ms for a full three-loop step. It stops as soon as it is unsure.",
    copy: "The last few tokens already appeared earlier in the question or answer, so we propose the (up to 15) tokens that came after them last time. No model run needed.",
  };
  function dgRender() {
    const ctx = $("dg-ctx"), prop = $("dg-prop");
    const st = DG.step, cls = DG.mode === "draft" ? "p-d" : "p-c";
    $("dg-plabel").textContent = DG.mode === "draft" ? "Loop-1 draft" : "Copied from earlier";
    $("dg-s1").textContent = S1[DG.mode];
    ctx.innerHTML = ""; prop.innerHTML = "";
    for (let i = 0; i < N_CTX; i++) { const b = document.createElement("div"); b.className = "box ctx"; ctx.appendChild(b); }
    if (st >= 4) {
      for (let i = 0; i < N_OK; i++) { const b = document.createElement("div"); b.className = "box new " + cls; b.textContent = i + 1; ctx.appendChild(b); }
      const v = document.createElement("div"); v.className = "box new v"; v.textContent = "v"; ctx.appendChild(v);
    }
    for (let i = 0; i < N_PROP; i++) {
      const b = document.createElement("div");
      b.className = "box " + cls + (st < 1 || st >= 4 ? " hide" : "");
      if (st >= 3 && st < 4) b.className += i < N_OK ? " ok" : " no";
      b.textContent = i + 1;
      prop.appendChild(b);
    }
    $("dg-sweep").classList.toggle("on", st >= 2 && st < 4);
    $("dg-steps").querySelectorAll("li").forEach((li) => li.classList.toggle("on", Number(li.dataset.step) === st));
  }
  function dgNext() {
    DG.step = (DG.step + 1) % 5;
    dgRender();
    if (DG.playing) DG.timer = setTimeout(dgNext, DG.step === 4 ? 2600 : DG.step === 0 ? 900 : 1800);
  }
  $("dg-mode").querySelectorAll("button").forEach((b) => b.addEventListener("click", () => {
    $("dg-mode").querySelectorAll("button").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
    DG.mode = b.dataset.mode; clearTimeout(DG.timer); DG.step = 0; dgRender();
    if (DG.playing) DG.timer = setTimeout(dgNext, 600);
  }));
  $("dg-play").addEventListener("click", () => {
    if (reduced) { DG.step = (DG.step + 1) % 5; dgRender(); return; }
    DG.playing = !DG.playing; clearTimeout(DG.timer);
    $("dg-play").textContent = DG.playing ? "Pause" : "Play";
    if (DG.playing) dgNext();
  });
  if (reduced) { DG.step = 4; $("dg-play").textContent = "Next step"; }
  dgRender();
  if (DG.playing) DG.timer = setTimeout(dgNext, 900);

  /* ---------- results table ---------- */
  const r0 = (v) => Math.round(v);
  $("r-t-s").innerHTML = `${r0(T.stock_mean_s)} s per answer<small>${T.stock_correct} of ${T.n} correct (${pct(T.stock_acc)}%)</small>`;
  $("r-t-r").innerHTML = `<b>${r0(T.router_mean_s)} s</b> per answer<small>${T.router_correct} of ${T.n} correct (${pct(T.router_acc)}%)</small>`;
  $("r-t-d").innerHTML = `<b>${f2(T.speedup_x)}× faster</b><small>${pct(T.time_saved)}% less time [${pct(T.time_saved_ci[0])}, ${pct(T.time_saved_ci[1])}]; accuracy ${signed(T.acc_diff_pp)} pts [${signed(T.acc_diff_ci_pp[0])}, ${signed(T.acc_diff_ci_pp[1])}]</small>`;
  $("r-q-s").innerHTML = `${r0(Q.stock_mean_s)} s per answer<small>${Q.stock_correct} of ${Q.n} correct (${pct(Q.stock_acc)}%)</small>`;
  $("r-q-r").innerHTML = `<b>${r0(Q.router_mean_s)} s</b> per answer<small>${Q.router_correct} of ${Q.n} correct (${pct(Q.router_acc)}%)</small>`;
  $("r-q-d").innerHTML = `<b>${f2(Q.speedup_x)}× faster</b><small>${pct(Q.time_saved)}% less time [${pct(Q.time_saved_ci[0])}, ${pct(Q.time_saved_ci[1])}]; accuracy ${signed(Q.acc_diff_pp)} pts [${signed(Q.acc_diff_ci_pp[0])}, ${signed(Q.acc_diff_ci_pp[1])}]</small>`;
  $("r-c-s").innerHTML = `${r0(C.stock_mean_s)} s per answer`;
  $("r-c-r").innerHTML = `<b>${r0(C.router_mean_s)} s</b> per answer`;
  $("r-c-d").innerHTML = `<b>${f2(C.speedup_x)}× faster</b><small>${pct(C.time_saved)}% less time [${pct(C.time_saved_ci[0])}, ${pct(C.time_saved_ci[1])}]</small>`;

  const VROWS = [["identical", "Identical to stock, token for token"], ["near_tie", "First difference is a near tie (within bf16 rounding)"],
    ["ambiguous_tie", "First difference is an exact tie"], ["state_mismatch", "Flagged, then re-checked: numeric"]];
  $("verd").innerHTML = VROWS.map(([k, lab]) => `<tr><th scope="row">${lab}</th><td class="num">${T.verdicts[k] || 0}</td><td class="num">${Q.verdicts[k] || 0}</td><td class="num">${C.verdicts[k] || 0}</td></tr>`).join("");

  /* ---------- scatter ---------- */
  const FAM = { bfcl: "Tool call (BFCL)", crux: "Code tracing (CRUXEval)", gsm8k: "Word problem (GSM8K)", ifeval: "Instruction following (IFEval)",
    math: "Competition math (MATH-500)", mmlu_pro: "Knowledge (MMLU-Pro)", proc: "Procedural task", single: "Chat, single turn", multi: "Chat, three turns" };
  const WORDS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"];
  let scMode = "t300";
  function drawScatter() {
    const m = D[scMode], svg = $("scatter");
    svg.innerHTML = "";
    const W = 440, H = 400, M = { l: 50, r: 24, t: 12, b: 42 };
    const lo = 4, hi = 1000, LO = Math.log10(lo), HI = Math.log10(hi);
    const sx = (v) => M.l + (Math.log10(v) - LO) / (HI - LO) * (W - M.l - M.r);
    const sy = (v) => H - M.b - (Math.log10(v) - LO) / (HI - LO) * (H - M.t - M.b);
    [10, 30, 100, 300, 1000].forEach((t) => {
      el("line", { x1: sx(t), x2: sx(t), y1: M.t, y2: H - M.b, stroke: css("--line"), "stroke-width": 1 }, svg);
      el("line", { x1: M.l, x2: W - M.r, y1: sy(t), y2: sy(t), stroke: css("--line"), "stroke-width": 1 }, svg);
      el("text", { x: sx(t), y: H - M.b + 16, "text-anchor": "middle" }, svg, t + " s");
      el("text", { x: M.l - 6, y: sy(t) + 4, "text-anchor": "end" }, svg, t + " s");
    });
    el("line", { x1: sx(lo), y1: sy(lo), x2: sx(hi), y2: sy(hi), stroke: css("--ink-3"), "stroke-width": 1.2 }, svg);
    el("line", { x1: sx(lo * 2), y1: sy(lo), x2: sx(hi), y2: sy(hi / 2), stroke: css("--ink-3"), "stroke-width": 1, "stroke-dasharray": "4 4" }, svg);
    const a = 480;
    el("text", { x: sx(a), y: sy(a) - 6, "text-anchor": "middle", transform: `rotate(-45 ${sx(a)} ${sy(a) - 6})` }, svg, "same time");
    const b2 = 16;
    el("text", { x: sx(b2), y: sy(b2 / 2) + 14, "text-anchor": "middle", transform: `rotate(-45 ${sx(b2)} ${sy(b2 / 2) + 14})` }, svg, "2× faster");
    el("text", { x: (M.l + W - M.r) / 2, y: H - 6, "text-anchor": "middle" }, svg, "Normal model, seconds per answer");
    const cy = (M.t + H - M.b) / 2;
    el("text", { x: 12, y: cy, "text-anchor": "middle", transform: `rotate(-90 12 ${cy})` }, svg, "With loop-1 drafting, seconds");
    const blue = css("--draft"), card = css("--card");
    m.points.forEach(([s, r, fam, ratio]) => {
      const slower = r > s;
      const dot = el("circle", { cx: sx(s), cy: sy(r), r: 4.5, fill: slower ? card : blue, stroke: slower ? blue : card, "stroke-width": slower ? 1.6 : 1.2 }, svg);
      const hit = el("circle", { cx: sx(s), cy: sy(r), r: 10, fill: "transparent" }, svg);
      const show = (ev) => { showTip(ev, `${FAM[fam] || fam}\nnormal ${f1(s)} s → drafting ${f1(r)} s (${f2(ratio)}×)`); dot.setAttribute("r", 6.5); };
      hit.addEventListener("mousemove", show); hit.addEventListener("click", show);
      hit.addEventListener("mouseleave", () => { hideTip(); dot.setAttribute("r", 4.5); });
    });
    $("sc-sub").textContent = scMode === "t300"
      ? `${m.n} sealed test items (H200 3g MIG). ${m.n - m.slower} of ${m.n} finished sooner with loop-1 drafting; hollow markers mark the other ${WORDS[m.slower] || m.slower}.`
      : scMode === "q"
      ? `${m.n} fresh questions. All ${m.n - m.slower} finished sooner with loop-1 drafting.`
      : `${m.n} oasst2 chat prompts. ${m.n - m.slower} of ${m.n} finished sooner with loop-1 drafting. Hollow markers mark the other ${WORDS[m.slower] || m.slower}.`;
  }
  $("sc-mode").querySelectorAll("button").forEach((b) => b.addEventListener("click", () => {
    $("sc-mode").querySelectorAll("button").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
    scMode = b.dataset.mode; drawScatter();
  }));
  redraws.push(drawScatter);

  /* ---------- per-family speed-up ---------- */
  function drawFam() {
    const svg = $("fam"); svg.innerHTML = "";
    const rows = Object.entries(D.families_t300).sort((a, b) => b[1].speedup_x - a[1].speedup_x);
    const W = 440, M = { l: 168, r: 56, t: 8, b: 30 }, rh = 36, H = M.t + rows.length * rh + M.b;
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    const maxX = 2.5, x = (v) => M.l + (v / maxX) * (W - M.l - M.r);
    [0, 1, 2].forEach((t) => {
      el("line", { x1: x(t), x2: x(t), y1: M.t, y2: H - M.b, stroke: t === 1 ? css("--ink-3") : css("--line"), "stroke-dasharray": t === 1 ? "3 3" : "" }, svg);
      el("text", { x: x(t), y: H - M.b + 16, "text-anchor": "middle" }, svg, t + "×");
    });
    el("text", { x: x(1) + 4, y: H - 4 }, svg, "stock = 1×");
    rows.forEach(([f, v], k) => {
      const yy = M.t + k * rh + 8, bh = 18;
      el("text", { x: M.l - 10, y: yy + 13, "text-anchor": "end", style: `fill:${css("--ink-2")}` }, svg, (FAM[f] || f).replace(/ \(.*\)/, ""));
      el("text", { x: M.l - 10, y: yy + 26, "text-anchor": "end", class: "sm" }, svg, `${(FAM[f].match(/\((.*)\)/) || [, ""])[1]}${FAM[f].includes("(") ? " · " : ""}n=${v.n}`);
      const w = x(v.speedup_x) - x(0);
      el("path", { d: `M${x(0)},${yy} h${w - 4} a4,4 0 0 1 4,4 v${bh - 8} a4,4 0 0 1 -4,4 h${-(w - 4)} Z`, fill: css("--draft") }, svg);
      el("text", { x: x(v.speedup_x) + 6, y: yy + 13, class: "lab" }, svg, f2(v.speedup_x) + "×");
    });
  }
  redraws.push(drawFam);

  /* ---------- token sources ---------- */
  function drawSrc() {
    const box = $("srcbars"); box.innerHTML = "";
    const share = (cnt, T) => {
      const lo = Math.round((100 * cnt[0]) / T), hi = Math.round((100 * cnt[1]) / T);
      return lo === hi ? lo + "%" : `${pct(cnt[0] / T)}–${pct(cnt[1] / T)}%`;
    };
    const num = (v) => v.toLocaleString("en-US");
    [["Sealed 300", T], ["Fresh 75", Q], ["Chat 30", C]].forEach(([name, m]) => {
      const row = document.createElement("div"); row.className = "srcrow";
      row.innerHTML = `<div class="nm">${name}<small>${f2(m.tokens_per_forward)} tokens per 3-loop forward</small></div><div class="bar"></div>`;
      const bar = row.querySelector(".bar"), T = m.tokens, oc = m.origin_counts;
      [["c", oc.copy, "copied"], ["d", oc.draft, "drafted by p1"], ["v", oc.verifier, "the verifier's own token"]].forEach(([c, cnt, lab]) => {
        const seg = document.createElement("div"); seg.className = c; seg.style.flex = String((cnt[0] + cnt[1]) / 2);
        seg.textContent = share(cnt, T);
        seg.title = `${cnt[0] === cnt[1] ? num(cnt[0]) : num(cnt[0]) + "–" + num(cnt[1])} of ${num(T)} tokens: ${lab}`;
        bar.appendChild(seg);
      });
      box.appendChild(row);
    });
    $("src-sub").textContent = `Shares of the ${num(T.tokens)}, ${num(Q.tokens)} and ${num(C.tokens)} tokens the router emitted, counted per round from the journals, with each answer's final round counting only the tokens emitted before generation stopped, at a stop token or the 3,072-token cap. Forwards include the one prefill per answer. Every copied or drafted token was checked by stock 3-loop Mini.`;
  }
  drawSrc();

  applyTheme();
})();
