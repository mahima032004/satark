// Satark on-device engine (Layer 1). Same lexicon + scoring as the Python server rules,
// so the demo works fully offline in the browser and nothing leaves the phone.

const PUNCT = /[.,!?;:"'\u201c\u201d\u2018\u2019()\[\]{}|\u0964\u0965\u2026\-\u2013\u2014\/\\]+/g;

export function normalize(text) {
  let t = (text || "").toLowerCase();
  // spellings speech-to-text mixes up: ी/ि ू/ु ई/इ ऊ/उ ॉ/ो, no nukta or ं/ँ (same as app/engine/lexicon.py)
  t = t.replace(/[\u093c\u0901\u0902]/g, "").replace(/\u0940/g, "\u093f").replace(/\u0942/g, "\u0941")
    .replace(/\u0908/g, "\u0907").replace(/\u090a/g, "\u0909").replace(/\u0949/g, "\u094b").replace(/\u0911/g, "\u0913");
  t = t.replace(/’/g, "'").replace(/'/g, "");
  t = t.replace(PUNCT, " ").replace(/([a-z])\1+/g, "$1");
  return t.replace(/\s+/g, " ").trim();
}

const isAscii = (s) => /^[\x00-\x7F]*$/.test(s);
const escapeRe = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

function compile(p) {
  if (p.startsWith("re:")) { // a regular expression, written for normalised text
    const rx = new RegExp(p.slice(3));
    return { original: p, find: (t) => rx.test(t) };
  }
  const n = normalize(p);
  if (isAscii(n)) {
    const rx = new RegExp("(?<![a-z0-9])" + escapeRe(n) + "(?![a-z0-9])");
    return { original: p, find: (t) => rx.test(t) };
  }
  return { original: p, find: (t) => t.includes(n) };
}

export class Lexicon {
  constructor(data) {
    this.data = data;
    this.thresholds = data.thresholds;
    this.categories = {};
    for (const [id, c] of Object.entries(data.categories)) {
      this.categories[id] = { id, weight: c.weight, en: c.en, hi: c.hi, why_hi: c.why_hi, why_en: c.why_en, matchers: c.patterns.map(compile) };
    }
    this.safe = data.safe.patterns.map(compile);
    this.safePenalty = data.safe.penalty;
    this.safeSuppresses = new Set(data.safe.suppresses);
    this.combos = data.combos;
    this.scamTypes = data.scam_types;
  }
  static async load(url = "data/lexicon.json") {
    const r = await fetch(url);
    return new Lexicon(await r.json());
  }
  scan(text) {
    const norm = normalize(text);
    const safeHits = this.safe.filter((m) => m.find(norm)).map((m) => m.original);
    const hits = {};
    for (const [id, cat] of Object.entries(this.categories)) {
      if (safeHits.length && this.safeSuppresses.has(id)) continue;
      const found = cat.matchers.filter((m) => m.find(norm)).map((m) => m.original);
      if (found.length) hits[id] = found;
    }
    return { hits, safeHits };
  }
}

export class LocalSession {
  constructor(lex) {
    this.lex = lex;
    this.flagsMap = {};
    this.safeHits = [];
    this.utts = [];
    this.risk = 0;
    this.level = "safe";
    this.alertPending = false;
    this.detectedAt = null;
    this.timeline = [];
  }
  add(text, who = "caller", t = 0) {
    text = (text || "").trim();
    if (!text) return;
    const idx = this.utts.length;
    this.utts.push({ idx, who, text, t });
    const { hits, safeHits } = this.lex.scan(text);
    for (const s of safeHits) if (!this.safeHits.includes(s)) this.safeHits.push(s);
    for (const [id, pats] of Object.entries(hits)) {
      const f = this.flagsMap[id];
      if (f) { for (const p of pats) if (!f.patterns.includes(p)) f.patterns.push(p); }
      else {
        const c = this.lex.categories[id];
        this.flagsMap[id] = { category: id, en: c.en, hi: c.hi, evidence: text, patterns: [...pats], line: idx };
      }
    }
    this._update();
  }
  combosHit() {
    const present = new Set(Object.keys(this.flagsMap));
    return this.lex.combos
      .filter((c) => c.all.every((x) => present.has(x)) && (!c.any.length || c.any.some((x) => present.has(x))))
      .sort((a, b) => b.bonus - a.bonus);
  }
  rulesScore() {
    let s = 0;
    for (const [id, f] of Object.entries(this.flagsMap)) {
      const w = this.lex.categories[id].weight;
      s += w * (1 + 0.35 * Math.min(f.patterns.length - 1, 2));
    }
    const combos = this.combosHit();
    if (combos.length) s += combos[0].bonus + 0.3 * combos.slice(1).reduce((a, c) => a + c.bonus, 0);
    s -= Math.min(this.safeHits.length, 2) * this.lex.safePenalty;
    return Math.max(0, Math.min(100, s));
  }
  get elapsed() { return this.utts.length ? this.utts[this.utts.length - 1].t : 0; }
  _update() {
    const s = this.rulesScore();
    this.risk = s >= this.risk ? s : Math.max(s, this.risk - 10);
    const th = this.lex.thresholds;
    const prev = this.level;
    if (this.level === "danger" && this.risk >= th.danger_exit) { /* hysteresis */ }
    else if (this.risk >= th.danger) this.level = "danger";
    else if (this.risk >= th.caution) this.level = "caution";
    else this.level = "safe";
    if (this.level === "danger" && prev !== "danger") {
      this.alertPending = true;
      if (!this.detectedAt) this.detectedAt = { line: this.utts.length - 1, t: Math.round(this.elapsed * 10) / 10 };
    }
    this.timeline.push([this.elapsed, this.risk]);
  }
  scamTypeId() {
    const c = this.combosHit();
    if (c.length) return c[0].id;
    return this.level !== "safe" ? "suspicious" : null;
  }
  scamType() {
    const id = this.scamTypeId();
    if (!id) return null;
    const st = this.lex.scamTypes[id];
    return { id, en: st.en, hi: st.hi };
  }
  flags() {
    return Object.values(this.flagsMap).sort((a, b) => a.line - b.line).map((f) => ({
      id: f.category, en: f.en, hi: f.hi, why_hi: this.lex.categories[f.category].why_hi, why_en: this.lex.categories[f.category].why_en, evidence: f.evidence, matched: f.patterns.slice(0, 4), line: f.line,
      t: this.utts[f.line] ? this.utts[f.line].t : 0,
    }));
  }
  analysis() {
    return {
      type: "analysis", risk: Math.round(this.risk), level: this.level, scam_type: this.scamType(), flags: this.flags(),
      safe_signals: this.safeHits, engines: { rules: Math.round(this.rulesScore()), ml: null, llm: null },
      lines: this.utts.length, t: this.elapsed,
    };
  }
  warning() {
    const id = this.scamTypeId() || "suspicious";
    const st = this.lex.scamTypes[id] || this.lex.scamTypes.suspicious;
    return { type: "alert", scam_type: this.scamType(), warning_hi: st.warning_hi, warning_en: st.warning_en,
      advice_hi: st.advice_hi, risk: Math.round(this.risk), t: this.elapsed };
  }
  popAlert() {
    if (!this.alertPending) return null;
    this.alertPending = false;
    return this.warning();
  }
  summary() {
    const a = this.analysis();
    const verdict = { danger: "scam", caution: "suspicious", safe: "safe" }[this.level];
    const quotes = a.flags.map((f) => f.evidence).slice(0, 5);
    const st = a.scam_type;
    const complaint = `Suspected fraud call. Type: ${st ? st.en : "Suspicious call"}. Satark risk score: ${a.risk}%. ` +
      `Detected at ${this.detectedAt ? this.detectedAt.t : "-"} s into the call. Key statements by caller: ${quotes.join(" | ")}`;
    return { type: "summary", verdict, analysis: a, detected_at: this.detectedAt, timeline: this.timeline,
      transcript: this.utts, complaint_text: complaint, advice_hi: verdict !== "safe" ? this.warning().advice_hi : [] };
  }
}
