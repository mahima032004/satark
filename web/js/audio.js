// Records from the microphone (for "play the recording to the mic") with a level meter.
export class Recorder {
  constructor(onLevel) { this.onLevel = onLevel; this.chunks = []; }
  async start() {
    this.stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: false, noiseSuppression: true, autoGainControl: true } });
    const type = ["audio/webm;codecs=opus", "audio/webm", "audio/ogg;codecs=opus", "audio/mp4"].find((t) => window.MediaRecorder && MediaRecorder.isTypeSupported(t)) || "";
    this.rec = new MediaRecorder(this.stream, type ? { mimeType: type } : undefined);
    this.chunks = [];
    this.rec.ondataavailable = (e) => { if (e.data && e.data.size) this.chunks.push(e.data); };
    this.rec.start(250);
    try {
      this.ctx = new AudioContext();
      const an = this.ctx.createAnalyser();
      an.fftSize = 512;
      this.ctx.createMediaStreamSource(this.stream).connect(an);
      const buf = new Uint8Array(an.fftSize);
      const tick = () => {
        if (!this.ctx) return;
        an.getByteTimeDomainData(buf);
        let s = 0;
        for (const v of buf) s += ((v - 128) / 128) ** 2;
        this.onLevel && this.onLevel(Math.sqrt(s / buf.length));
        this.raf = requestAnimationFrame(tick);
      };
      tick();
    } catch (_) {}
  }
  stop() {
    return new Promise((resolve) => {
      const done = () => {
        const type = (this.rec && this.rec.mimeType) || "audio/webm";
        const blob = new Blob(this.chunks, { type });
        this.cleanup();
        resolve(blob);
      };
      if (this.rec && this.rec.state !== "inactive") { this.rec.onstop = done; this.rec.stop(); } else done();
    });
  }
  cleanup() {
    cancelAnimationFrame(this.raf);
    try { this.stream && this.stream.getTracks().forEach((t) => t.stop()); } catch (_) {}
    try { this.ctx && this.ctx.close(); } catch (_) {}
    this.ctx = null;
  }
}

// Text-to-speech with separate voices for caller / user / Satark, in Hindi or English.
export class Voice {
  constructor() {
    this.enabled = true;
    this.voices = [];
    const load = () => { this.voices = (window.speechSynthesis && speechSynthesis.getVoices()) || []; };
    load();
    if (window.speechSynthesis) speechSynthesis.onvoiceschanged = load;
  }
  list(lang) {
    if (lang === "en") {
      const inEn = this.voices.filter((v) => /en[-_]IN/i.test(v.lang));
      return inEn.length ? inEn : this.voices.filter((v) => /^en/i.test(v.lang));
    }
    return this.voices.filter((v) => /hi[-_]IN/i.test(v.lang));
  }
  pick(role, lang) {
    const L = this.list(lang);
    if (!L.length) return null;
    const male = L.find((v) => /hemant|madhur|prabhat|ravi|male|david|guy/i.test(v.name));
    const female = L.find((v) => /kalpana|swara|heera|neerja|female|zira|google/i.test(v.name));
    if (role === "caller") return male || L[0];
    if (role === "satark") return female || L[L.length - 1];
    return female || L[0];
  }
  has(lang) { return this.list(lang).length > 0; }
  cancel() { try { speechSynthesis.cancel(); } catch (_) {} }
  speak(text, role = "caller", { lang = "hi", priority = false } = {}) {
    return new Promise((resolve) => {
      if (!this.enabled || !window.speechSynthesis) return resolve(false);
      const v = this.pick(role, lang);
      if (!v) return resolve(false);
      if (priority) this.cancel();
      const u = new SpeechSynthesisUtterance(text);
      u.voice = v;
      u.lang = v.lang;
      u.rate = role === "satark" ? 0.98 : 1.02;
      u.pitch = role === "caller" ? 0.8 : role === "user" ? 1.25 : 1.05;
      let done = false;
      const finish = () => { if (!done) { done = true; resolve(true); } };
      u.onend = finish;
      u.onerror = finish;
      setTimeout(finish, Math.min(20000, 1500 + text.length * 110)); // some browsers never fire onend
      try { speechSynthesis.speak(u); } catch (_) { finish(); }
    });
  }
}

export class Ringtone {
  start() {
    this.stop();
    try {
      this.ctx = new AudioContext();
      const ring = () => {
        if (!this.ctx) return;
        const t = this.ctx.currentTime;
        for (const f of [0, 0.45]) {
          const o = this.ctx.createOscillator();
          const g = this.ctx.createGain();
          o.type = "sine";
          o.frequency.value = 440;
          const o2 = this.ctx.createOscillator();
          o2.frequency.value = 480;
          o.connect(g); o2.connect(g); g.connect(this.ctx.destination);
          g.gain.setValueAtTime(0, t + f);
          g.gain.linearRampToValueAtTime(0.06, t + f + 0.02);
          g.gain.setValueAtTime(0.06, t + f + 0.38);
          g.gain.linearRampToValueAtTime(0, t + f + 0.4);
          o.start(t + f); o2.start(t + f); o.stop(t + f + 0.41); o2.stop(t + f + 0.41);
        }
      };
      ring();
      this.timer = setInterval(ring, 2600);
    } catch (_) {}
  }
  stop() {
    clearInterval(this.timer);
    try { this.ctx && this.ctx.close(); } catch (_) {}
    this.ctx = null;
  }
}


// Chrome / Edge speech recognition, used to "listen" when no Satark server is running.
export class BrowserASR {
  constructor(lang, onFinal, onError) {
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    this.supported = !!SR;
    if (!SR) return;
    this.rec = new SR();
    this.rec.lang = lang;
    this.rec.continuous = true;
    this.rec.interimResults = false;
    this.active = false;
    this.rec.onresult = (e) => {
      for (let i = e.resultIndex; i < e.results.length; i++) if (e.results[i].isFinal) onFinal(e.results[i][0].transcript.trim());
    };
    this.rec.onerror = (e) => { if (e.error !== "no-speech" && e.error !== "aborted") onError && onError(e.error); };
    this.rec.onend = () => { if (this.active) { try { this.rec.start(); } catch (_) {} } };
  }
  start() { if (this.supported) { this.active = true; try { this.rec.start(); } catch (_) {} } }
  stop() { if (this.supported) { this.active = false; try { this.rec.stop(); } catch (_) {} } }
}
