function setPressed(buttons, selected) {
  for (const button of buttons) {
    const pressed = button === selected;
    button.classList.toggle("active", pressed);
    button.setAttribute("aria-pressed", String(pressed));
  }
}

function readPreference(key) {
  try {
    return localStorage.getItem(key);
  } catch {
    return null;
  }
}

function savePreference(key, value) {
  try {
    localStorage.setItem(key, value);
  } catch {
    // Reading controls still work when browser storage is unavailable.
  }
}

function isRegularClick(event) {
  return (
    event.button === 0 &&
    !event.altKey &&
    !event.ctrlKey &&
    !event.metaKey &&
    !event.shiftKey
  );
}

function setupLibrary(main) {
  const buttons = main.querySelectorAll(".library-tabs button");
  const shelves = main.querySelectorAll(".library-shelf");

  for (const button of buttons) {
    button.addEventListener("click", () => {
      const { shelf } = button.dataset;
      setPressed(buttons, button);
      for (const section of shelves) {
        section.hidden =
          shelf !== "all" && section.dataset.collection !== shelf;
      }
    });
  }
}

function setupVideo(main) {
  const poster = main.querySelector("[data-video-id]");
  if (!poster) return;

  poster.addEventListener("auxclick", (event) => {
    if (event.button === 1) window.siteAnalytics?.track("music-youtube-link");
  });
  poster.addEventListener("click", (event) => {
    if (!isRegularClick(event)) {
      window.siteAnalytics?.track("music-youtube-link");
      return;
    }
    event.preventDefault();

    const frame = document.createElement("iframe");
    frame.src = `https://www.youtube-nocookie.com/embed/${poster.dataset.videoId}?autoplay=1&playsinline=1&rel=0`;
    frame.title = "Rhapsody on the Prince of Yue | 東都越王賦";
    frame.referrerPolicy = "strict-origin-when-cross-origin";
    frame.allow = "autoplay; encrypted-media; picture-in-picture; web-share";
    frame.allowFullscreen = true;
    const player = poster.querySelector(".youtube-player");
    poster.replaceWith(player);
    player.replaceChildren(frame);
    window.siteAnalytics?.track("music-embedded-player-opened");
    frame.focus({ preventScroll: true });
  });
}

function setupFilmPronunciationNote(main) {
  const note = main.querySelector(".film-pronunciation-note");
  if (!note) return;

  const buttons = [...note.querySelectorAll("[data-film-note-lang]")];
  for (const button of buttons) {
    button.addEventListener("click", () => {
      note.dataset.filmNoteMode = button.dataset.filmNoteLang;
      setPressed(buttons, button);
    });
  }

  note.querySelector("[data-jump-pronunciation]").addEventListener("click", (event) => {
    if (!isRegularClick(event)) return;
    const reader = main.querySelector("#yue-reader");
    if (reader.querySelector(".pronunciation-controls").hidden)
      reader.querySelector('.toggle [data-mode="both"]').click();
    const label = reader.querySelector("#yue-pronunciation-label");
    label.tabIndex = -1;
    label.focus({ preventScroll: true });
  });
}

function setupPreface(main, fragment) {
  const preface = main.querySelector("#yue-preface");
  if (!preface) return;

  const buttons = [...preface.querySelectorAll("[data-preface-lang]")];
  const disclosure = preface.querySelector(".preface-expand");
  const label = disclosure.querySelector("[data-preface-expand-label]");
  const arrow = disclosure.querySelector(".preface-expand-icon");
  const readingTime = preface.querySelector("[data-preface-time]");
  const storageKey = `${preface.dataset.edition || "yue"}-preface-language`;

  function showExpanded(expanded) {
    preface.dataset.prefaceExpanded = String(expanded);
    disclosure.setAttribute("aria-expanded", String(expanded));
    const chinese = preface.dataset.prefaceMode === "zh";
    const labels = chinese
      ? ["閱讀完整作者序", "收起作者序"]
      : ["Read the full author’s note", "Collapse author’s note"];
    label.textContent = labels[Number(expanded)];
    label.lang = chinese ? "zh-Hant" : "en";
    arrow.textContent = expanded ? "↑" : "↓";
    if (preface.dataset.edition === "yan") {
      const estimates = {
        both: "About 4 min read · 約四分鐘",
        zh: "約兩分鐘 · About 2 min read",
        en: "About 2 min read · 約兩分鐘",
      };
      readingTime.textContent = estimates[preface.dataset.prefaceMode];
    }
    readingTime.hidden = expanded;
  }

  function showLanguage(button) {
    preface.dataset.prefaceMode = button.dataset.prefaceLang;
    setPressed(buttons, button);
    showExpanded(preface.dataset.prefaceExpanded === "true");
  }

  const preferred = readPreference(storageKey);
  showLanguage(
    buttons.find((button) => button.dataset.prefaceLang === preferred) ??
      buttons[0],
  );
  if (fragment === preface.id || fragment === "yue-note-title")
    showExpanded(true);

  for (const button of buttons) {
    button.addEventListener("click", () => {
      showLanguage(button);
      savePreference(storageKey, button.dataset.prefaceLang);
      window.siteAnalytics?.track(`preface-language-${button.dataset.prefaceLang}`);
    });
  }

  for (const link of main.querySelectorAll("[data-open-preface]")) {
    link.addEventListener("click", (event) => {
      if (isRegularClick(event)) showExpanded(true);
    });
  }

  disclosure.addEventListener("click", () => {
    showExpanded(preface.dataset.prefaceExpanded !== "true");
    preface.focus({ preventScroll: true });
    preface.scrollIntoView({ block: "start" });
  });
}

function setupPronunciation(reader) {
  const controls = reader.querySelector(".pronunciation-controls");
  if (!controls) return null;

  const { sections, pinyin } = JSON.parse(
    reader.querySelector("[data-pronunciation-data]").textContent,
  );
  const titleTargets = reader
    .closest("#reader")
    .querySelectorAll(".yue-title h1, .yue-text-heading h3");
  const bindings = [];
  const key = `${reader.dataset.edition || "yue"}-reader-pronunciation`;
  const buttons = [...controls.querySelectorAll("[data-pronunciation-option]")];
  const attribution = reader.querySelector(".pronunciation-attribution");
  const stored = readPreference(key);
  // Preserve the choice of returning readers who enabled the original toggle.
  let preferred = buttons.find((button) => button.dataset.pronunciationOption === stored);
  if (!preferred)
    preferred = buttons[!reader.dataset.edition && readPreference(`${reader.id}-zhuyin`) === "on" ? 1 : 0];
  let rendered = "off";

  function bind(targets, tokens) {
    const nodes = [];
    for (const target of targets) {
      const walker = document.createTreeWalker(target, NodeFilter.SHOW_TEXT);
      while (walker.nextNode()) nodes.push(walker.currentNode);
    }
    const actual = nodes.map((node) => node.data).join("").replace(/\s/g, "");
    if (actual !== tokens.map(([char]) => char).join("")) return false;

    let offset = 0;
    for (const node of nodes) {
      const syllables = Array.from(node.data, (char) =>
        /\s/.test(char) ? null : tokens[offset++][1],
      );
      if (syllables.some(Boolean)) {
        bindings.push({ node, syllables, inserted: [] });
      }
    }
    return true;
  }

  for (const title of titleTargets) {
    if (!bind([title], sections.title)) return null;
  }
  for (const [id, tokens] of Object.entries(sections)) {
    if (id === "title") continue;
    const paragraphs = reader.querySelectorAll(`#${CSS.escape(id)} .chinese > p`);
    if (!bind(paragraphs, tokens)) return null;
  }

  function update() {
    const available = ["both", "chinese", "chinese-parallel"].includes(
      reader.dataset.mode,
    );
    const mode = available ? preferred.dataset.pronunciationOption : "off";
    controls.hidden = !available;
    if (attribution) attribution.hidden = mode === "off";
    setPressed(buttons, preferred);
    if (rendered === mode) return;

    const edition = reader.closest("#reader");
    edition.dataset.pronunciation = mode;
    for (const binding of bindings) {
      if (mode === "off") {
        const [first, ...rest] = binding.inserted;
        first.replaceWith(binding.node);
        for (const node of rest) node.remove();
        binding.inserted = [];
        continue;
      }

      if (rendered === "off") {
        binding.inserted = Array.from(binding.node.data, (char, index) => {
          if (!binding.syllables[index]) return document.createTextNode(char);
          const ruby = document.createElement("ruby");
          ruby.className = "pronunciation-ruby";
          ruby.append(char, document.createElement("rt"));
          return ruby;
        });
        binding.node.replaceWith(...binding.inserted);
      }

      for (const [index, node] of binding.inserted.entries()) {
        const reading = binding.syllables[index];
        if (!reading) continue;
        const rt = node.lastElementChild;
        rt.lang = mode === "pinyin" ? "zh-Latn-pinyin" : "zh-Bopo";
        rt.textContent = mode === "pinyin" ? pinyin[reading] : reading;
      }
    }
    rendered = mode;
  }

  for (const button of buttons) {
    button.addEventListener("click", () => {
      preferred = button;
      savePreference(key, button.dataset.pronunciationOption);
      update();
      window.siteAnalytics?.track(`pronunciation-${button.dataset.pronunciationOption}`);
    });
  }
  return update;
}

function setupReader(main) {
  const reader = main.querySelector("#yue-reader");
  if (!reader) return;

  const modes = reader.querySelectorAll(".toggle [data-mode]");
  const annotationToggle = reader.querySelector("#yue-annotation-toggle");
  const triggers = [...reader.querySelectorAll("[data-note]")];
  const updatePronunciation = setupPronunciation(reader);
  let activeNote;
  let activeTrigger;

  function setExpanded(id, expanded) {
    for (const button of triggers) {
      if (button.dataset.note === id)
        button.setAttribute("aria-expanded", String(expanded));
    }
  }

  function closeNote(restoreFocus = false) {
    if (!activeNote) return;

    activeNote.hidden = true;
    setExpanded(activeNote.id, false);
    if (restoreFocus) activeTrigger.focus();
    activeNote = undefined;
    activeTrigger = undefined;
  }

  const modeStorageKey = `${reader.dataset.edition || "yue"}-reader-mode`;

  function showMode(button) {
    closeNote();
    reader.dataset.mode = button.dataset.mode;
    setPressed(modes, button);
    updatePronunciation?.();
  }

  const savedMode = readPreference(modeStorageKey);
  const savedButton = [...modes].find(
    (button) => button.dataset.mode === savedMode,
  );
  if (savedButton) showMode(savedButton);
  else updatePronunciation?.();

  for (const button of modes) {
    button.addEventListener("click", () => {
      showMode(button);
      savePreference(modeStorageKey, button.dataset.mode);
      window.siteAnalytics?.track(`reader-language-${button.dataset.mode}`);
    });
  }

  if (window.siteAnalytics) {
    const readingControls = reader.querySelector(".reader-head");
    const observer = new IntersectionObserver((entries) => {
      if (!entries.some((entry) => entry.isIntersecting && entry.intersectionRatio >= 0.5)) return;
      if (document.visibilityState !== "visible") return;
      window.siteAnalytics.track(`reader-language-${reader.dataset.mode}`);
      const notation = reader.closest("#reader").dataset.pronunciation;
      if (notation && notation !== "off") window.siteAnalytics.track(`pronunciation-${notation}`);
      observer.disconnect();
    }, { threshold: 0.5 });
    observer.observe(readingControls);
  }

  annotationToggle.addEventListener("click", () => {
    const enabled = reader.dataset.annotations === "off";
    reader.dataset.annotations = enabled ? "on" : "off";
    annotationToggle.setAttribute("aria-pressed", String(enabled));
    annotationToggle.textContent = enabled
      ? "Annotations: on"
      : "Annotations: off";
    for (const trigger of triggers) {
      trigger.setAttribute("aria-disabled", String(!enabled));
      trigger.tabIndex = enabled ? 0 : -1;
    }
    if (!enabled) closeNote();
    window.siteAnalytics?.track(enabled ? "annotations-enabled" : "annotations-disabled");
  });

  reader.addEventListener("click", (event) => {
    const trigger = event.target.closest("[data-note]");
    if (trigger) {
      event.preventDefault();
      if (trigger.getAttribute("aria-disabled") === "true") return;
      const id = trigger.dataset.note;
      const wasOpen = activeNote?.id === id;
      closeNote();
      if (wasOpen) return;
      activeNote = reader.querySelector("#" + CSS.escape(id));
      activeTrigger = trigger;
      activeNote.hidden = false;
      window.siteAnalytics?.track("historical-annotation-opened", id);
      setExpanded(id, true);
      activeNote.focus({ preventScroll: true });
      activeNote.scrollIntoView({ block: "nearest" });
    }
    if (event.target.closest("[data-close-note]")) closeNote(true);
  });

  reader.addEventListener("keydown", (event) => {
    if (event.key === "Escape") closeNote(true);
    if (event.key === " " && event.target.matches("[data-note]")) {
      event.preventDefault();
      event.target.click();
    }
  });
}

function setupLetterReturn(main) {
  const index = main.querySelector(".letter-index");
  if (!index) return null;

  const key = "letters-index-position";
  for (const letter of index.querySelectorAll(".letter-index-item")) {
    letter.addEventListener("click", (event) => {
      if (!isRegularClick(event)) return;
      try {
        sessionStorage.setItem(
          key,
          JSON.stringify({
            card: letter.id,
            top: letter.getBoundingClientRect().top,
          }),
        );
      } catch {
        // The return links always have a fragment for the corresponding card.
      }
    });
  }

  return (fragment) => {
    if (!fragment?.startsWith("letter-card-")) return;
    const card = document.getElementById(fragment);
    if (!card || !index.contains(card)) return;
    card.focus({ preventScroll: true });
    try {
      const previous = JSON.parse(sessionStorage.getItem(key));
      if (previous?.card === fragment) {
        sessionStorage.removeItem(key);
        window.scrollBy(0, card.getBoundingClientRect().top - previous.top);
      }
    } catch {
      // The fragment still puts readers back at the correct entry.
    }
  };
}

function setupPage(main, fragment = location.hash.slice(1)) {
  setupLibrary(main);
  setupVideo(main);
  setupFilmPronunciationNote(main);
  setupReader(main);
  setupPreface(main, fragment);
  return setupLetterReturn(main);
}

if (!document.querySelector("template[data-route]")) {
  const restoreLetter = setupPage(document.querySelector("main"));
  if (restoreLetter && location.hash) {
    window.addEventListener(
      "pageshow",
      async (event) => {
        // Native browser Back already restores the index during history traversal.
        if (
          event.persisted ||
          performance.getEntriesByType("navigation")[0]?.type === "back_forward"
        )
          return;
        await document.fonts.ready;
        requestAnimationFrame(() => restoreLetter(location.hash.slice(1)));
      },
      { once: true },
    );
  }
}
