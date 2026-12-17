// Landing page: language switch, sound-wave bars, calm scroll reveals.
import { initLang } from "./i18n.js";

initLang();

// sound waves are just a row of bars that breathe at different offsets
for (const w of document.querySelectorAll(".wave[data-bars]")) {
  const n = +w.dataset.bars || 10;
  w.innerHTML = Array.from({ length: n }, (_, i) => `<i style="--i:${(i * 7) % n}"></i>`).join("");
}

// reveal sections as they scroll into view
const els = document.querySelectorAll(".reveal");
if ("IntersectionObserver" in window && !matchMedia("(prefers-reduced-motion: reduce)").matches) {
  const io = new IntersectionObserver((entries) => {
    for (const e of entries) {
      if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); }
    }
  }, { rootMargin: "0px 0px -12% 0px", threshold: 0.08 });
  els.forEach((el, i) => {
    if (el.classList.contains("say")) el.style.setProperty("--d", `${(i % 3) * 0.06}s`);
    io.observe(el);
  });
} else {
  els.forEach((el) => el.classList.add("in"));
}

// a photo that is missing or broken shows the sound-wave board instead
for (const img of document.querySelectorAll("figure.photo img")) {
  if (img.complete && img.naturalWidth === 0) img.closest("figure").classList.add("nophoto");
}
