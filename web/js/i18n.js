// Satark language switch. Hindi is the default; the choice is remembered on this device.
// Text in the HTML comes as pairs: <span data-lang="hi">…</span><span data-lang="en">…</span>
// Text built by scripts comes from STR below via t(key).

const KEY = "satark_lang";

export function getLang() {
  return document.documentElement.lang === "en" ? "en" : "hi";
}

export function setLang(lang) {
  lang = lang === "en" ? "en" : "hi";
  document.documentElement.lang = lang;
  try { localStorage.setItem(KEY, lang); } catch (_) {}
  applyAttrs();
  document.querySelectorAll("[data-lang-toggle]").forEach(updateToggle);
  document.dispatchEvent(new CustomEvent("langchange", { detail: { lang } }));
}

function applyAttrs() {
  const L = getLang();
  document.querySelectorAll("[data-ph-hi]").forEach((el) => { el.placeholder = el.dataset[L === "hi" ? "phHi" : "phEn"]; });
  document.querySelectorAll("[data-title-hi]").forEach((el) => {
    const v = el.dataset[L === "hi" ? "titleHi" : "titleEn"];
    el.title = v;
    el.setAttribute("aria-label", v);
  });
  const th = document.querySelector("meta[name='title-hi']");
  if (th) document.title = L === "hi" ? th.content : document.querySelector("meta[name='title-en']").content;
}

function updateToggle(btn) {
  const L = getLang();
  btn.textContent = L === "hi" ? "English" : "हिंदी";
  btn.setAttribute("aria-label", L === "hi" ? "Switch to English" : "हिंदी में देखें");
}

export function initLang() {
  applyAttrs();
  document.querySelectorAll("[data-lang-toggle]").forEach((btn) => {
    updateToggle(btn);
    btn.addEventListener("click", () => setLang(getLang() === "hi" ? "en" : "hi"));
  });
}

export function t(key, vars = {}) {
  const L = getLang();
  let s = (STR[L] && STR[L][key]) ?? STR.en[key] ?? key;
  for (const [k, v] of Object.entries(vars)) s = s.replaceAll(`{${k}}`, v);
  return s;
}

export const STR = {
  hi: {
    level_safe: "सुरक्षित", level_caution: "सावधान", level_danger: "खतरनाक",
    verdict_danger: "बहुत खतरनाक कॉल", verdict_caution: "संदिग्ध कॉल, सावधान रहें", verdict_safe: "कोई खतरा नहीं दिखा",
    verdict_waiting: "कॉल शुरू होने का इंतज़ार", listening_now: "सतर्क सुन रहा है...",
    out_of: "/ 100",
    why_h: "क्यों खतरनाक है", found_h: "जांच में क्या मिला", what_now: "अब क्या करें", full_talk: "पूरी बातचीत",
    in_call: "कॉल में कहा गया", at: "पर",
    no_reasons: "अभी तक कोई खतरनाक बात नहीं मिली।",
    safe_tip: "इस कॉल में ठगी की कोई चाल नहीं मिली। फिर भी ओटीपी, पिन या पासवर्ड कभी किसी को मत बताइए।",
    genuine: "असली कॉल के संकेत भी मिले: {list}",
    ai_says: "एआई की राय:",
    caught_at: "कॉल के {t} पर खतरा पकड़ा गया",
    copy_complaint: "शिकायत का टेक्स्ट कॉपी करें", copied: "कॉपी हो गया",
    tell_family: "परिवार को WhatsApp करें", call_1930: "1930 पर कॉल करें",
    family_msg: "सतर्क अलर्ट: मुझे अभी एक धोखाधड़ी वाली कॉल आई है ({type})। रिस्क {risk}/100। कृपया मुझसे बात कीजिए।",
    suspicious: "संदिग्ध कॉल",
    tag_scam: "स्कैम", tag_genuine: "असली",
    // audio check
    pick_or_drop: "रिकॉर्डिंग यहाँ छोड़ें, या चुनने के लिए दबाएं",
    formats: "MP3, WAV, M4A, OGG, WhatsApp वॉइस नोट · 25 MB तक",
    or: "या",
    listen_btn: "सतर्क को सुनाएं", stop_btn: "सुनाना बंद करें",
    listen_hint: "फ़ोन का स्पीकर माइक के पास रखें और रिकॉर्डिंग चलाएं",
    recorded: "माइक से रिकॉर्डिंग",
    check_btn: "जांचें", checking: "जांच हो रही है...",
    step1: "आवाज़ सुन रहा है", step2: "बातें लिख रहा है", step3: "चालें पहचान रहा है", step4: "रिपोर्ट बना रहा है",
    empty_t: "रिपोर्ट यहाँ दिखेगी", empty_d: "रिकॉर्डिंग दीजिए और जांचें दबाइए।",
    err_server: "फाइल की जांच के लिए सतर्क का सर्वर चाहिए, जो अभी नहीं चल रहा। लैपटॉप पर run.bat चलाकर http://localhost:8000 खोलें (README में तरीका है)। माइक से सुनाने वाला तरीका Chrome में बिना सर्वर भी चलता है।",
    err_stt_off: "सर्वर पर आवाज़ से टेक्स्ट बनाने की सेटिंग नहीं है। .env फाइल में GROQ_API_KEY डालें (मुफ़्त) और सर्वर दोबारा चलाएं।",
    err_stt_loading: "आवाज़ वाला मॉडल अभी डाउनलोड या लोड हो रहा है। एक-दो मिनट बाद फिर कोशिश करें।",
    err_empty: "फाइल खाली है।", err_too_big: "फाइल बहुत बड़ी है, {mb} MB तक की फाइल दें।",
    err_no_speech: "इस रिकॉर्डिंग में कोई साफ़ बात सुनाई नहीं दी।", err_failed: "जांच नहीं हो सकी: {detail}",
    err_mic: "माइक्रोफ़ोन नहीं मिला या अनुमति नहीं मिली। एड्रेस बार के बाएँ वाले आइकन से Microphone को Allow करें और पेज रीलोड करें।",
    err_no_asr: "बिना सर्वर के सुनने के लिए Chrome या Edge चाहिए।",
    err_heard_nothing: "कुछ सुनाई नहीं दिया। आवाज़ थोड़ी तेज़ करके फिर कोशिश करें।",
    browser_mode: "सर्वर नहीं चल रहा, इसलिए Chrome की स्पीच पहचान से सुना जा रहा है।",
    lang_label: "कॉल की भाषा",
  },
  en: {
    level_safe: "Safe", level_caution: "Caution", level_danger: "Dangerous",
    verdict_danger: "A very dangerous call", verdict_caution: "Suspicious call, be careful", verdict_safe: "No danger found",
    verdict_waiting: "Waiting for a call", listening_now: "Satark is listening...",
    out_of: "/ 100",
    why_h: "Why it is dangerous", found_h: "What Satark found", what_now: "What to do now", full_talk: "Full conversation",
    in_call: "Said on the call", at: "at",
    no_reasons: "Nothing dangerous so far.",
    safe_tip: "No scam tactic was found in this call. Still, never share an OTP, PIN or password with anyone.",
    genuine: "Signs of a genuine call were also found: {list}",
    ai_says: "AI's view:",
    caught_at: "Danger caught at {t} into the call",
    copy_complaint: "Copy complaint text", copied: "Copied",
    tell_family: "Tell family on WhatsApp", call_1930: "Call 1930",
    family_msg: "Satark alert: I just got a likely scam call ({type}). Risk {risk}/100. Please talk to me.",
    suspicious: "Suspicious call",
    tag_scam: "Scam", tag_genuine: "Genuine",
    pick_or_drop: "Drop a recording here, or tap to choose",
    formats: "MP3, WAV, M4A, OGG, WhatsApp voice notes · up to 25 MB",
    or: "or",
    listen_btn: "Let Satark listen", stop_btn: "Stop listening",
    listen_hint: "Hold the phone speaker near the mic and play the recording",
    recorded: "Recorded from the mic",
    check_btn: "Check it", checking: "Checking...",
    step1: "Listening to the audio", step2: "Writing down the words", step3: "Spotting the tricks", step4: "Preparing the report",
    empty_t: "The report shows up here", empty_d: "Give a recording and press Check it.",
    err_server: "Checking a file needs the Satark server, which is not running. Run run.bat on your laptop and open http://localhost:8000 (see the README). Letting Satark listen through the mic works in Chrome even without the server.",
    err_stt_off: "Speech-to-text is not set up on the server. Put a free GROQ_API_KEY in the .env file and restart the server.",
    err_stt_loading: "The speech model is still downloading or loading. Try again in a minute or two.",
    err_empty: "The file is empty.", err_too_big: "The file is too big. Please use a file up to {mb} MB.",
    err_no_speech: "No clear speech was heard in this recording.", err_failed: "Could not check it: {detail}",
    err_mic: "No microphone, or permission was refused. Allow the microphone from the icon left of the address bar and reload the page.",
    err_no_asr: "Listening without the server needs Chrome or Edge.",
    err_heard_nothing: "Nothing was heard. Turn the volume up a little and try again.",
    browser_mode: "The server is not running, so Chrome's speech recognition is listening.",
    lang_label: "Language of the call",
  },
};
