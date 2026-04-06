const API_URL = "http://localhost:5000/generate";

const topicInput = document.getElementById("topicInput");
const platformSelect = document.getElementById("platformSelect");
const generateForm = document.getElementById("generateForm");
const generateBtn = document.getElementById("generateBtn");
const statusEl = document.getElementById("status");

const hookText = document.getElementById("hookText");
const captionText = document.getElementById("captionText");
const hashtagsWrap = document.getElementById("hashtagsWrap");

const toneButtons = Array.from(document.querySelectorAll(".tone-btn"));
const copyButtons = Array.from(document.querySelectorAll(".copy-btn"));

let selectedTone = "funny";
let selectedPlatform = platformSelect?.value || "instagram";
const copiedTimers = {};
const originalGenerateLabel = (generateBtn.textContent || "Generate").trim();

function getCopiedSpan(field) {
  return document.querySelector(`[data-copied-for="${field}"]`);
}

function clearCopied(field) {
  const el = getCopiedSpan(field);
  if (!el) return;
  el.textContent = "";
  const t = copiedTimers[field];
  if (t) window.clearTimeout(t);
  copiedTimers[field] = null;
}

function clearCopiedTimer(field) {
  const t = copiedTimers[field];
  if (t) window.clearTimeout(t);
  copiedTimers[field] = null;
}

function setStatus(message, { isError } = {}) {
  statusEl.textContent = message;
  statusEl.classList.toggle("is-error", Boolean(isError));
}

function setActiveTone(tone) {
  selectedTone = tone;
  for (const btn of toneButtons) {
    const isActive = btn.dataset.tone === tone;
    btn.classList.toggle("is-active", isActive);
  }
}

function clearOutput() {
  hookText.textContent = "-";
  captionText.textContent = "-";
  hashtagsWrap.innerHTML = "";
  clearCopied("hook");
  clearCopied("caption");
  clearCopied("hashtags");
}

function renderHashtags(hashtags) {
  hashtagsWrap.innerHTML = "";

  const list = Array.isArray(hashtags) ? hashtags : [];
  if (list.length === 0) {
    const el = document.createElement("span");
    el.className = "chip";
    el.textContent = "#captiongenerator";
    hashtagsWrap.appendChild(el);
    return;
  }

  for (const tag of list) {
    const el = document.createElement("span");
    el.className = "chip";
    el.textContent = tag;
    hashtagsWrap.appendChild(el);
  }
}

async function copyToClipboard(text) {
  const value = String(text ?? "");

  try {
    await navigator.clipboard.writeText(value);
    return;
  } catch {
    // Fallback for older browsers / restricted contexts.
    const ta = document.createElement("textarea");
    ta.value = value;
    ta.setAttribute("readonly", "");
    ta.style.position = "fixed";
    ta.style.top = "-1000px";
    ta.style.left = "-1000px";
    document.body.appendChild(ta);
    ta.select();
    document.execCommand("copy");
    document.body.removeChild(ta);
  }
}

function showCopied(field) {
  const el = getCopiedSpan(field);
  if (!el) return;

  el.textContent = "Copied!";
  clearCopiedTimer(field);

  copiedTimers[field] = window.setTimeout(() => {
    const out = getCopiedSpan(field);
    if (out) out.textContent = "";
    copiedTimers[field] = null;
  }, 1200);
}

function getCopyText(field) {
  if (field === "hook") return (hookText.textContent || "").trim();
  if (field === "caption") return (captionText.textContent || "").trim();
  if (field === "hashtags") {
    const tags = Array.from(hashtagsWrap.querySelectorAll(".chip")).map((el) =>
      el.textContent.trim()
    );
    return tags.join(" ");
  }
  return "";
}

for (const btn of copyButtons) {
  btn.addEventListener("click", async () => {
    const field = btn.dataset.copy;
    if (!field) return;

    try {
      const text = getCopyText(field);
      await copyToClipboard(text);
      showCopied(field);
      setStatus("Copied.", { isError: false });
    } catch (err) {
      setStatus(err?.message || "Copy failed.", { isError: true });
    }
  });
}

async function generateCaption({ topic, tone, platform }) {
  const res = await fetch(API_URL, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ topic, tone, platform }),
  });

  if (!res.ok) {
    let detail = "";
    try {
      const err = await res.json();
      detail = err && err.error ? `: ${err.error}` : "";
    } catch {
      // ignore
    }
    throw new Error(`Request failed (${res.status})${detail}`);
  }

  return res.json();
}

toneButtons.forEach((btn) => {
  btn.addEventListener("click", () => {
    setActiveTone(btn.dataset.tone);
  });
});

if (platformSelect) {
  platformSelect.addEventListener("change", () => {
    selectedPlatform = platformSelect.value || "instagram";
  });
}

generateForm.addEventListener("submit", async (e) => {
  e.preventDefault();

  const topic = (topicInput.value || "").trim();
  if (!topic) {
    setStatus("Enter a topic first.", { isError: true });
    return;
  }

  generateBtn.disabled = true;
  generateBtn.classList.add("is-loading");
  generateBtn.textContent = "Generating...";
  setStatus("Generating...", { isError: false });
  clearOutput();

  try {
    const data = await generateCaption({
      topic,
      tone: selectedTone,
      platform: selectedPlatform,
    });
    hookText.textContent = data.hook ?? "-";
    captionText.textContent = data.caption ?? "-";
    renderHashtags(data.hashtags);
    setStatus("Done.", { isError: false });
  } catch (err) {
    setStatus(err.message || "Something went wrong.", { isError: true });
  } finally {
    generateBtn.disabled = false;
    generateBtn.classList.remove("is-loading");
    generateBtn.textContent = originalGenerateLabel;
  }
});

