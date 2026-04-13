export function id(x) {
  return document.getElementById(x);
}

function setStatus(message, isError = false) {
  const status = id("status");
  status.textContent = message;
  status.style.color = isError ? "#c24d3c" : "#6a8f7a";
}

function showPhrasePreview(phrase) {
  const preview = id("phrase-preview");
  if (!phrase) {
    preview.hidden = true;
    preview.textContent = "";
    return;
  }

  preview.hidden = false;
  preview.textContent = `Created phrase: ${phrase}`;
}

let sounds = [
  "Hello",
  "How are you?",
  "I'm doing great.",
  "I'm hungry.",
  "Water please.",
  "Bye!",
];

const starterNeeds = [
  "I want",
  "I need",
  "Help me",
  "More",
  "All done",
  "Water",
  "Bathroom",
  "Stop",
  "Wait",
];

const starterActions = [
  "Go",
  "Look",
  "Open",
  "Play",
  "Eat",
  "Drink",
];

const starterFeelings = [
  "Happy",
  "Sad",
  "Tired",
  "Hungry",
  "Thirsty",
  "Mad",
  "Okay",
];

export function playWord(word) {
  let utterance = new SpeechSynthesisUtterance(word.replace(/[^A-Za-z ]/g, ""));
  speechSynthesis.speak(utterance);
}

// --- Sounds tab: quick-play buttons ---
for (let sound of sounds) {
  let btn = document.createElement("button");
  btn.textContent = sound;
  btn.onclick = () => {
    playWord(sound.replace(/[^A-Za-z ]/g, ""));
  };
  id("interactive-buttons").append(btn);
}

// --- Image upload form ---
id("upload-form").addEventListener("submit", async (event) => {
  event.preventDefault();

  const submitButton = event.currentTarget.querySelector('button[type="submit"]');
  let file = id("image-input").files[0];
  if (!file) {
    setStatus("Choose a picture first.", true);
    return;
  }

  let formData = new FormData();
  formData.append("image", file);

  submitButton.disabled = true;
  setStatus("Creating phrase...");
  showPhrasePreview("");

  try {
    let response = await fetch("/analyze", {
      method: "POST",
      body: formData,
    });
    let data = await response.json();

    if (!response.ok) {
      throw new Error(data.error || "Upload failed.");
    }

    if (!data.phrase) {
      throw new Error("No phrase was created.");
    }

    const result = addPhraseButton(data.phrase, true);
    if (!result.ok && result.reason === "duplicate") {
      showPhrasePreview("");
      setStatus("Phrase already exists.", true);
      return;
    }

    if (!result.ok) {
      throw new Error("No phrase button was created.");
    }

    showPhrasePreview(result.phrase);
    setStatus("Phrase button created.");
    id("image-input").value = "";
  } catch (error) {
    const message =
      error instanceof TypeError
        ? "Could not reach the server. Make sure `npm start` is running, then refresh and try again."
        : error.message;
    showPhrasePreview("");
    setStatus(message, true);
  } finally {
    submitButton.disabled = false;
  }
});

// --- Tab switching ---
document.querySelectorAll(".tab").forEach((tab) => {
  tab.addEventListener("click", () => {
    document
      .querySelectorAll(".tab")
      .forEach((t) => t.classList.remove("active"));
    document
      .querySelectorAll(".panel")
      .forEach((p) => p.classList.remove("active"));
    tab.classList.add("active");
    document.getElementById(tab.dataset.tab).classList.add("active");
  });
});

// --- Sentence builder ---
let sentence = [];

function renderStrip() {
  const strip = id("strip");
  strip.innerHTML = "";
  strip.classList.toggle("empty", sentence.length === 0);
  sentence.forEach((item, i) => {
    const block = document.createElement("div");
    block.className = "block";
    block.innerHTML = `${item.label}<button class="block-remove" data-i="${i}">x</button>`;
    strip.appendChild(block);
  });
  strip.querySelectorAll(".block-remove").forEach((btn) => {
    btn.addEventListener("click", () => {
      sentence.splice(Number(btn.dataset.i), 1);
      renderStrip();
    });
  });
}

function addBuilderWord(containerId, text) {
  const button = document.createElement("button");
  button.textContent = text;
  button.addEventListener("click", () => {
    sentence.push({ label: text, sound: text });
    renderStrip();
  });
  id(containerId).appendChild(button);
}

function populateBuilderCategory(containerId, words) {
  words.forEach((word) => addBuilderWord(containerId, word));
}

populateBuilderCategory("phrase-btns", starterNeeds);
populateBuilderCategory("action-btns", starterActions);
populateBuilderCategory("feeling-btns", starterFeelings);

id("btn-undo").addEventListener("click", () => {
  sentence.pop();
  renderStrip();
});

id("btn-clear").addEventListener("click", () => {
  sentence = [];
  renderStrip();
});

id("btn-speak").addEventListener("click", async () => {
  if (sentence.length === 0) return;
  const btn = id("btn-speak");
  btn.disabled = true;
  for (let i = 0; i < sentence.length; i++) {
    // const audio = new Audio(sound_prefix + sentence[i].sound + sound_suffix);
    // await new Promise((res) => {
    playWord(sentence[i].sound.replace(/[^A-Za-z ]/g, ""));
    // audio.onended = res;
    // audio.onerror = res;
    // audio.play().catch(res);
    // });
    if (i < sentence.length - 1) await new Promise((r) => setTimeout(r, 250));
  }
  btn.disabled = false;
});

renderStrip();
const transitions = [
  "and",
  "because",
  "so",
  "then",
  "or",
  "if",
  "when",
];
// Transition words pls don't remove again
transitions.forEach((word) => {
  const tb = document.createElement("button");
  tb.textContent = word;
  tb.addEventListener("click", () => {
    sentence.push({ label: word, sound: word });
    renderStrip();
  });
  id("transition-btns").appendChild(tb);
});
// Adding custom phrases
id("clearStorageBtn").addEventListener("click", () => {
  localStorage.clear();
  location.reload();
});

id("customPhraseBtn").addEventListener("click", function () {
  const result = addPhraseButton(prompt("Enter text for new button:"), true);
  if (!result.ok && result.reason === "duplicate") {
    setStatus("Phrase already exists.", true);
    showPhrasePreview("");
  } else if (result.ok) {
    setStatus("Phrase button created.");
    showPhrasePreview(result.phrase);
  }
});

(() => {
  let customPhrases = JSON.parse(localStorage.getItem("custom_phrases"));
  if (customPhrases === null) return;
  for (const x of customPhrases) {
    addPhraseButton(x, false);
  }
})();

export function addPhraseButton(phrase, isNew) {
  if (!phrase || typeof phrase !== "string") {
    return { ok: false, reason: "invalid", phrase: null };
  }
  const text = phrase.trim();
  if (!text) {
    return { ok: false, reason: "invalid", phrase: null };
  }

  const alreadyExists = sounds.includes(text);

  if (isNew && !alreadyExists) {
    let customPhrases = JSON.parse(localStorage.getItem("custom_phrases"));
    if (customPhrases === null) customPhrases = [];
    if (!customPhrases.includes(text)) {
      customPhrases.push(text);
    }
    localStorage.setItem("custom_phrases", JSON.stringify(customPhrases));
  }

  if (alreadyExists) {
    return { ok: false, reason: "duplicate", phrase: text };
  }

  sounds.push(text);

  const quickBtn = document.createElement("button");
  quickBtn.textContent = text;
  quickBtn.onclick = () => {
    playWord(text.replace(/[^A-Za-z ]/g, ""));
  };
  id("interactive-buttons").append(quickBtn);

  addBuilderWord("custom-btns", text);

  return { ok: true, reason: "created", phrase: text };
}
