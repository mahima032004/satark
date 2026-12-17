import { Lexicon, LocalSession } from "./engine.js";
import { Recorder, Voice, Ringtone, BrowserASR } from "./audio.js";
import { t, getLang, initLang, STR } from "./i18n.js";

// ------------------------------------------------------------------ helpers
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const escapeRe = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
const mmss = (x) => { x = Math.max(0, Math.round(x || 0)); return `${String(Math.floor(x / 60)).padStart(2, "0")}:${String(x % 60).padStart(2, "0")}`; };
const pick = (hi, en) => (getLang() === "hi" ? hi : en);
const icon = (id) => `<svg aria-hidden="true"><use href="#${id}"/></svg>`;
const API = (window.SATARK_API || "").replace(/\/$/, "");
const apiUrl = (p) => (API ? `${API}/${p}` : p);

function toast(msg) {
  const el = $("#toast");
  el.textContent = msg;
  el.classList.add("show");
  clearTimeout(toast._t);
  toast._t = setTimeout(() => el.classList.remove("show"), 2200);
}

const state = { lex: null, scenarios: [], health: null, call: null };
const voice = new Voice();
const ring = new Ringtone();

// mark the words Satark flagged in a line of text (only `only` patterns when given)
function highlight(text, only) {
  const pats = only && only.length ? only : Object.values(state.lex.scan(text).hits).flat();
  let html = esc(text);
  for (const p of [...new Set(pats)].sort((a, b) => b.length - a.length)) {
    let rx;
    if (p.startsWith("re:")) {
      try { rx = new RegExp("(?:" + p.slice(3) + ")[\\u0900-\\u0963\\u0966-\\u097F]*", "g"); } catch (_) { continue; }
    } else {
      const ascii = /^[\x00-\x7F]*$/.test(p);
      rx = new RegExp(escapeRe(esc(p)) + (ascii ? "" : "[\\u0900-\\u0963\\u0966-\\u097F]*"), ascii ? "gi" : "g");
    }
    html = html.replace(rx, (x) => (x.includes("<mark>") || !x.trim() ? x : `<mark>${x}</mark>`));
  }
  return html;
}

// ------------------------------------------------------------------ the report (used by both tools)
class Report {
  constructor(el, kind) { this.el = el; this.kind = kind; this.data = null; this.shown = 0; }
  empty() {
    this.data = null;
    const img = "img/wave.svg";
    const title = this.kind === "demo" ? pick("सतर्क की रिपोर्ट यहाँ बनेगी", "Satark's report builds up here") : t("empty_t");
    const desc = this.kind === "demo" ? pick("कोई कॉल चुनिए और उठाइए। हर खतरनाक बात यहाँ उसके कारण के साथ दिखेगी।", "Pick a call and answer it. Every dangerous line shows up here with the reason.") : t("empty_d");
    this.el.innerHTML = `<div class="rep-empty"><img src="${img}" alt="" style="width:130px"/><h3>${esc(title)}</h3><p>${esc(desc)}</p></div>`;
  }
  async loading(steps) {
    this.data = null;
    this.el.innerHTML = `<div class="rep-loading"><div class="bars"><i></i><i></i><i></i><i></i><i></i></div><div class="step"></div></div>`;
    const my = (this._load = Symbol());
    for (let i = 0; this._load === my; i = (i + 1) % steps.length) {
      const s = $(".step", this.el);
      if (!s) return;
      s.textContent = steps[i]();
      await sleep(1600);
    }
  }
  shell() {
    this._load = null;
    this.shown = 0;
    this.el.innerHTML = `<div class="rep lv-safe">
      <div class="rep-head">
        <div class="score"><svg viewBox="0 0 150 150"><circle class="bg" cx="75" cy="75" r="62"/><circle class="fg" cx="75" cy="75" r="62" stroke-dasharray="389.6" stroke-dashoffset="389.6"/></svg>
          <div class="num"><span class="v">0</span><small>${esc(t("out_of"))}</small></div></div>
        <div><span class="lvl"></span><h3 class="verdict"></h3><div class="stype"></div><div class="caught"></div></div>
      </div>
      <div class="ai" hidden></div>
      <h4 class="why-h"></h4><ol class="reasons"></ol><p class="gen-note"></p>
      <div class="final" hidden>
        <div class="safe-box" hidden></div>
        <h4 class="adv-h"></h4><ul class="advice"></ul>
        <details class="talk"><summary></summary><ol></ol></details>
        <div class="acts"></div>
      </div>
    </div>`;
  }
  // data: { analysis, transcript:[{t,text}], detectedAt, final, complaint }
  update(data) {
    this.data = data;
    if (!$(".rep", this.el)) this.shell();
    const a = data.analysis;
    const L = getLang();
    const rep = $(".rep", this.el);
    rep.className = `rep lv-${a.level}`;
    // score
    const from = this.shown, to = a.risk, t0 = performance.now();
    const step = (now) => {
      const k = Math.min(1, (now - t0) / 600);
      const v = Math.round(from + (to - from) * (1 - Math.pow(1 - k, 3)));
      const n = $(".score .v", this.el);
      if (n) n.textContent = v;
      if (k < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
    this.shown = to;
    $(".score .fg", this.el).style.strokeDashoffset = 389.6 * (1 - to / 100);
    $(".score small", this.el).textContent = t("out_of");
    $(".lvl", this.el).textContent = t("level_" + a.level);
    const waiting = !data.final && !(data.transcript || []).length;
    $(".verdict", this.el).textContent = waiting ? (this.kind === "demo" ? t("verdict_waiting") : t("listening_now")) : t("verdict_" + a.level);
    $(".stype", this.el).innerHTML = a.scam_type ? `<b>${esc(pick(a.scam_type.hi, a.scam_type.en))}</b> · ${esc(pick(a.scam_type.en, a.scam_type.hi))}` : "";
    $(".caught", this.el).innerHTML = data.detectedAt != null ? `${icon("i-bolt")}${esc(t("caught_at", { t: mmss(data.detectedAt) }))}` : "";
    const ai = $(".ai", this.el);
    const aiText = pick(a.llm_reason_hi, a.llm_reason_en) || a.llm_reason_hi || a.llm_reason_en;
    ai.hidden = !aiText;
    ai.innerHTML = aiText ? `<b>${esc(t("ai_says"))}</b> ${esc(aiText)}` : "";
    // reasons
    $(".why-h", this.el).textContent = a.level === "safe" && data.final ? t("found_h") : t("why_h");
    const flags = a.flags || [];
    $(".reasons", this.el).innerHTML = flags.length ? flags.map((f, i) => {
      const cat = state.lex.categories[f.id] || {};
      return `<li class="reason"><span class="n">${i + 1}</span><div><b>${esc(L === "hi" ? f.hi : f.en)}</b>
        <p>${esc(L === "hi" ? f.why_hi || cat.why_hi || "" : f.why_en || cat.why_en || "")}</p>
        <blockquote><small>${esc(t("in_call"))} · ${mmss(f.t)}</small>${highlight(f.evidence, f.matched)}</blockquote></div></li>`;
    }).join("") : `<li class="none">${esc(t("no_reasons"))}</li>`;
    const gen = a.safe_signals && a.safe_signals.length ? t("genuine", { list: a.safe_signals.slice(0, 3).join(", ") }) : "";
    $(".gen-note", this.el).textContent = gen;
    // final part
    const fin = $(".final", this.el);
    fin.hidden = !data.final;
    if (!data.final) return;
    const safe = a.level === "safe";
    const sb = $(".safe-box", this.el);
    sb.hidden = !safe;
    sb.textContent = safe ? t("safe_tip") : "";
    const st = a.scam_type && state.lex.scamTypes[a.scam_type.id];
    $(".adv-h", this.el).textContent = t("what_now");
    $(".adv-h", this.el).hidden = safe;
    const adv = safe || !st ? [] : (L === "hi" ? st.advice_hi : st.advice_en || st.advice_hi);
    $(".advice", this.el).innerHTML = adv.map((x) => `<li>${esc(x)}</li>`).join("");
    $(".talk summary", this.el).textContent = t("full_talk");
    $(".talk ol", this.el).innerHTML = (data.transcript || []).map((u) => `<li><span class="ts">${mmss(u.t)}</span><span>${highlight(u.text)}</span></li>`).join("");
    const type = a.scam_type ? pick(a.scam_type.hi, a.scam_type.en) : t("suspicious");
    const wa = `https://wa.me/?text=${encodeURIComponent(t("family_msg", { type, risk: a.risk }))}`;
    $(".acts", this.el).innerHTML = safe ? "" : `
      <button class="btn butter" data-act="copy">${icon("i-copy")}${esc(t("copy_complaint"))}</button>
      <a class="btn" href="${wa}" target="_blank" rel="noopener">${icon("i-chat")}${esc(t("tell_family"))}</a>
      <a class="btn rose" href="tel:1930">${icon("i-phone")}${esc(t("call_1930"))}</a>
      <a class="btn sky" href="https://cybercrime.gov.in" target="_blank" rel="noopener">${icon("i-web")}cybercrime.gov.in</a>`;
    const copy = $('[data-act="copy"]', this.el);
    if (copy) copy.addEventListener("click", async () => {
      const text = `[${new Date().toLocaleString("en-IN")}] ${data.complaint || ""}`;
      try { await navigator.clipboard.writeText(text); } catch (_) {
        const ta = document.createElement("textarea"); ta.value = text; document.body.appendChild(ta); ta.select(); document.execCommand("copy"); ta.remove();
      }
      toast(t("copied"));
    });
  }
  refresh() { if (this.data) { this.shell(); this.update(this.data); } else if (!this._load) this.empty(); }
}
const demoReport = new Report($("#demoReport"), "demo");
const checkReport = new Report($("#checkReport"), "check");

// ================================================================== DEMO CALLS
function setScreen(s) { $("#screen").dataset.state = s; }
function setLevel(level, risk) {
  $("#phone").dataset.level = level;
  $("#riskChip").dataset.level = level;
  $("#riskChip").textContent = Math.round(risk);
}
function startTimer(call) {
  call.t0 = performance.now();
  call.timer = setInterval(() => { $("#callTimer").textContent = mmss((performance.now() - call.t0) / 1000); }, 500);
}
const callElapsed = (call) => Math.round(((performance.now() - call.t0) / 1000) * 10) / 10;

function addBubble(text, who, translation) {
  const b = document.createElement("div");
  b.className = `bubble ${who === "user" ? "user" : "caller"}`;
  b.innerHTML = `${highlight(text)}${translation ? `<span class="tr">${esc(translation)}</span>` : ""}`;
  $("#transcript").appendChild(b);
  $("#transcript").scrollTop = 1e9;
}

function renderScenarios() {
  const L = getLang();
  $("#scenarios").innerHTML = state.scenarios.map((s, i) => `
    <button class="scn" data-id="${esc(s.id)}">
      <span class="scn-top"><span class="scn-title">${esc(L === "hi" ? s.title_hi : s.title_en)}</span><span class="scn-tag ${s.tag}">${esc(t("tag_" + s.tag))}</span></span>
      <span class="scn-desc">${esc(L === "hi" ? s.desc_hi : s.desc_en)}</span>
    </button>`).join("");
  $$(".scn").forEach((el) => el.addEventListener("click", () => playScenario(state.scenarios.find((s) => s.id === el.dataset.id))));
  if (state.call) markScenario(state.call.sc.id);
}
function markScenario(id) { $$(".scn").forEach((el) => el.classList.toggle("playing", el.dataset.id === id)); }

function demoData(call, final = false) {
  return {
    analysis: call.session.analysis(),
    transcript: call.session.utts.map((u) => ({ t: u.t, text: u.text })),
    detectedAt: call.session.detectedAt ? call.session.detectedAt.t : null,
    final,
    complaint: call.session.summary().complaint_text,
  };
}

async function playScenario(sc) {
  if (state.call) endCall({ silent: true });
  const L = getLang();
  const call = { sc, lang: L, running: true, paused: false, accepted: false, session: new LocalSession(state.lex) };
  state.call = call;
  markScenario(sc.id);
  $("#transcript").innerHTML = "";
  hideAlert();
  setLevel("safe", 0);
  const name = L === "hi" ? sc.caller.name_hi : sc.caller.name;
  $("#incName").textContent = name;
  $("#incNumber").textContent = sc.caller.number;
  $("#incInitial").textContent = (name || "?")[0];
  setScreen("incoming");
  demoReport.shell();
  demoReport.update(demoData(call));
  ring.start();
  if (window.innerWidth < 760) $(".phone-col").scrollIntoView({ behavior: "smooth", block: "start" });
}

async function acceptCall() {
  const call = state.call;
  if (!call || call.accepted) return;
  call.accepted = true;
  ring.stop();
  $("#callName").textContent = call.lang === "hi" ? call.sc.caller.name_hi : call.sc.caller.name;
  $("#callNumber").textContent = call.sc.caller.number;
  setScreen("incall");
  startTimer(call);
  const speakOn = () => $("#ttsToggle").checked && voice.enabled && voice.has(call.lang);
  await sleep(700);
  for (const ln of call.sc.lines) {
    while (call.running && call.paused) await sleep(150);
    if (!call.running) return;
    const said = call.lang === "hi" ? ln.text : ln.en;
    addBubble(said, ln.who, call.lang === "hi" ? ln.en : ln.text);
    if (speakOn()) await voice.speak(said, ln.who === "user" ? "user" : "caller", { lang: call.lang });
    else await sleep(Math.min(5200, 1300 + said.length * 36));
    if (!call.running) return;
    call.session.add(said, ln.who, callElapsed(call));
    const a = call.session.analysis();
    setLevel(a.level, a.risk);
    demoReport.update(demoData(call));
    const alert = call.session.popAlert();
    if (alert) showAlert(call, alert);
    await sleep(450);
  }
  await sleep(1000);
  while (call.running && call.paused) await sleep(150);
  if (call.running) endCall();
}

function showAlert(call, a) {
  call.paused = true;
  $("#alertType").textContent = a.scam_type ? pick(a.scam_type.hi, a.scam_type.en) : t("suspicious");
  $("#alertText").textContent = pick(a.warning_hi, a.warning_en);
  $("#alertOverlay").classList.add("show");
  const p = $("#phone");
  p.classList.remove("shake"); void p.offsetWidth; p.classList.add("shake");
  const type = a.scam_type ? pick(a.scam_type.hi, a.scam_type.en) : t("suspicious");
  $("#alertFamily").href = `https://wa.me/?text=${encodeURIComponent(t("family_msg", { type, risk: Math.round(a.risk) }))}`;
  voice.cancel();
  const L = getLang();
  if (voice.enabled) {
    if (L === "hi" && voice.has("hi")) voice.speak(a.warning_hi, "satark", { lang: "hi", priority: true });
    else if (voice.has("en")) voice.speak(a.warning_en, "satark", { lang: "en", priority: true });
  }
}
function hideAlert() { $("#alertOverlay").classList.remove("show"); }

function endCall({ silent = false } = {}) {
  const call = state.call;
  if (!call) return;
  call.running = false;
  state.call = null;
  clearInterval(call.timer);
  ring.stop();
  voice.cancel();
  hideAlert();
  markScenario(null);
  setScreen("idle");
  if (silent || !call.accepted || !call.session.utts.length) { if (!silent) demoReport.empty(); return; }
  demoReport.update(demoData(call, true));
}

// ================================================================== AUDIO CHECK
const check = { file: null, url: null, rec: null, asr: null, lines: [], t0: 0, timer: null, busy: false };

function setNote(msg) { $("#checkNote").textContent = msg || ""; }
function canUseServer() { return state.health && state.health.stt === "on"; }

function setPicked(file, label) {
  check.file = file;
  if (check.url) URL.revokeObjectURL(check.url);
  check.url = URL.createObjectURL(file);
  $("#picked").hidden = false;
  if (label && typeof label === "object") $("#pickedName").innerHTML = `<span data-lang="hi">${label.hi}</span><span data-lang="en">${label.en}</span>`;
  else $("#pickedName").textContent = label || file.name;
  $("#player").src = check.url;
  $("#analyzeBtn").disabled = false;
  setNote("");
}

function checkTexts() {
  $("#dropTitle").textContent = t("pick_or_drop");
  $("#dropFormats").textContent = t("formats");
  $("#orText").textContent = t("or");
  $("#recLbl").textContent = check.rec || check.asr ? t("stop_btn") : t("listen_btn");
  $("#listenHint").textContent = t("listen_hint");
  $("#langLabel").textContent = t("lang_label");
  $("#analyzeBtn").textContent = check.busy ? t("checking") : t("check_btn");
}

const STEPS = [() => t("step1"), () => t("step2"), () => t("step3"), () => t("step4")];

async function analyzeFile() {
  if (!check.file || check.busy) return;
  if (!state.health) return setNote(t("err_server"));
  if (state.health.stt === "off" || state.health.stt === "error") return setNote(t("err_stt_off"));
  if (state.health.stt === "loading") return setNote(t("err_stt_loading"));
  check.busy = true;
  checkTexts();
  setNote("");
  checkReport.loading(STEPS);
  const fd = new FormData();
  fd.append("file", check.file, check.file.name || "recording.webm");
  fd.append("lang", $("#callLang").value);
  try {
    const r = await fetch(apiUrl("api/analyze-audio"), { method: "POST", body: fd });
    const j = await r.json().catch(() => ({}));
    if (!r.ok) {
      const map = { stt_off: t("err_stt_off"), stt_loading: t("err_stt_loading"), empty: t("err_empty"), too_big: t("err_too_big", { mb: j.max_mb || 25 }),
        no_speech: t("err_no_speech"), stt_failed: t("err_failed", { detail: j.detail || r.status }) };
      throw new Error(map[j.error] || t("err_failed", { detail: j.detail || j.error || r.status }));
    }
    const s = j.summary;
    checkReport.shell();
    checkReport.update({ analysis: s.analysis, transcript: j.transcript, detectedAt: s.detected_at ? s.detected_at.t : null, final: true, complaint: s.complaint_text });
  } catch (e) {
    checkReport.empty();
    setNote(e.message || String(e));
  } finally {
    check.busy = false;
    checkTexts();
  }
}

function waveBars(n = 26) { $("#wave").innerHTML = "<i></i>".repeat(n); }
function setWave(level) {
  const bars = $$("#wave i");
  const h = Math.min(100, 8 + level * 520);
  bars.forEach((b, i) => { b.style.height = `${Math.max(8, h * (0.45 + 0.55 * Math.abs(Math.sin(i * 1.7 + performance.now() / 160))))}%`; });
}

async function toggleListen() {
  if (check.rec || check.asr) return stopListen();
  setNote("");
  check.lines = [];
  const useServer = canUseServer();
  try {
    check.rec = new Recorder((lvl) => setWave(lvl));
    await check.rec.start();
  } catch (_) {
    check.rec = null;
    if (useServer) return setNote(t("err_mic"));
  }
  if (!useServer) {
    const asr = new BrowserASR($("#callLang").value === "en" ? "en-IN" : "hi-IN",
      (txt) => { if (txt) check.lines.push({ t: (performance.now() - check.t0) / 1000, text: txt }); },
      (err) => setNote(/not-allowed|audio-capture/.test(err) ? t("err_mic") : t("err_failed", { detail: err })));
    if (!asr.supported) { if (check.rec) { check.rec.cleanup(); check.rec = null; } return setNote(t("err_no_asr")); }
    check.asr = asr;
    asr.start();
    setNote(t("browser_mode"));
  }
  check.t0 = performance.now();
  $("#recBtn").classList.add("rec");
  $("#recLive").hidden = false;
  waveBars();
  check.timer = setInterval(() => {
    const s = (performance.now() - check.t0) / 1000;
    $("#recTime").textContent = mmss(s);
    if (s > 300) stopListen(); // 5 minutes is plenty for one call
  }, 250);
  checkTexts();
}

async function stopListen() {
  clearInterval(check.timer);
  $("#recBtn").classList.remove("rec");
  $("#recLive").hidden = true;
  const rec = check.rec, asr = check.asr;
  check.rec = null;
  check.asr = null;
  checkTexts();
  if (asr) {
    asr.stop();
    if (rec) rec.cleanup();
    await sleep(700); // let the last sentence arrive
    if (!check.lines.length) return setNote(t("err_heard_nothing"));
    const s = new LocalSession(state.lex);
    check.lines.forEach((ln) => s.add(ln.text, "caller", Math.round(ln.t * 10) / 10));
    const sum = s.summary();
    checkReport.shell();
    checkReport.update({ analysis: sum.analysis, transcript: check.lines, detectedAt: sum.detected_at ? sum.detected_at.t : null, final: true, complaint: sum.complaint_text });
    return;
  }
  if (rec) {
    const blob = await rec.stop();
    if (!blob.size) return setNote(t("err_heard_nothing"));
    const ext = (blob.type.split("/")[1] || "webm").split(";")[0];
    const dur = mmss((performance.now() - check.t0) / 1000);
    setPicked(new File([blob], `recording.${ext}`, { type: blob.type }), { hi: `${STR.hi.recorded} · ${dur}`, en: `${STR.en.recorded} · ${dur}` });
    analyzeFile();
  }
}

// ================================================================== router + wiring
function showView(v) {
  if (v !== "check") v = "demo";
  $("#view-demo").hidden = v !== "demo";
  $("#view-check").hidden = v !== "check";
  $$(".seg a").forEach((a) => a.classList.toggle("on", a.dataset.view === v));
  if (v !== "demo" && state.call) endCall({ silent: true });
  if (v !== "check" && (check.rec || check.asr)) stopListen();
}

function onLang() {
  renderScenarios();
  checkTexts();
  demoReport.refresh();
  checkReport.refresh();
  $("#callLang").value = getLang();
}

function wire() {
  window.addEventListener("hashchange", () => showView(location.hash.slice(1)));
  $("#acceptBtn").addEventListener("click", acceptCall);
  $("#declineBtn").addEventListener("click", () => { endCall({ silent: true }); demoReport.empty(); });
  $("#endBtn").addEventListener("click", () => endCall());
  $("#alertHangup").addEventListener("click", () => endCall());
  $("#alertContinue").addEventListener("click", () => { hideAlert(); voice.cancel(); if (state.call) state.call.paused = false; });
  $("#soundBtn").addEventListener("click", () => {
    voice.enabled = !voice.enabled;
    if (!voice.enabled) voice.cancel();
    $("#soundBtn").classList.toggle("off", !voice.enabled);
    $("#soundBtn").innerHTML = icon(voice.enabled ? "i-sound" : "i-mute");
  });
  $("#fileInput").addEventListener("change", (e) => { const f = e.target.files[0]; if (f) setPicked(f); e.target.value = ""; });
  const drop = $("#drop");
  ["dragenter", "dragover"].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.add("over"); }));
  ["dragleave", "drop"].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.remove("over"); }));
  drop.addEventListener("drop", (e) => { const f = e.dataTransfer.files[0]; if (f) setPicked(f); });
  $("#recBtn").addEventListener("click", toggleListen);
  $("#analyzeBtn").addEventListener("click", analyzeFile);
  document.addEventListener("langchange", onLang);
  // presenter shortcuts on the demo: 1-6 pick a call, Space answers, Esc hangs up
  document.addEventListener("keydown", (e) => {
    if ($("#view-demo").hidden || /input|select|textarea/i.test(e.target.tagName) || e.ctrlKey || e.metaKey) return;
    if (/^[1-9]$/.test(e.key) && state.scenarios[+e.key - 1]) playScenario(state.scenarios[+e.key - 1]);
    else if ((e.key === " " || e.key === "Enter") && state.call && !state.call.accepted) { e.preventDefault(); acceptCall(); }
    else if (e.key === "Escape") endCall();
  });
  const tick = () => { const d = new Date(); $("#clock").textContent = `${d.getHours()}:${String(d.getMinutes()).padStart(2, "0")}`; };
  tick();
  setInterval(tick, 15000);
}

async function main() {
  initLang();
  const [lex, scenarios] = await Promise.all([Lexicon.load("data/lexicon.json"), fetch("data/scenarios.json").then((r) => r.json())]);
  state.lex = lex;
  state.scenarios = scenarios;
  wire();
  showView(location.hash.slice(1));
  onLang();
  demoReport.empty();
  checkReport.empty();
  try {
    const ctrl = new AbortController();
    setTimeout(() => ctrl.abort(), 2000);
    const r = await fetch(apiUrl("api/health"), { signal: ctrl.signal });
    const h = await r.json();
    if (h && h.ok) state.health = h;
  } catch (_) { state.health = null; }
  if (state.health && state.health.stt === "loading") {
    const poll = setInterval(async () => {
      try { state.health = await (await fetch(apiUrl("api/health"))).json(); } catch (_) {}
      if (!state.health || state.health.stt !== "loading") clearInterval(poll);
    }, 4000);
  }
}
main();
