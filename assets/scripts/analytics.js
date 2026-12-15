(() => {
  const settings = document.currentScript.dataset;
  const page = new URL(settings.canonicalUrl);
  if (window.top !== window.self || location.origin !== page.origin ||
      ![page.pathname, page.pathname + "index.html"].includes(location.pathname)) return;

  const preference = "umami.disabled";
  const opt = new URLSearchParams(location.search).get("analytics");
  try {
    if (opt === "off") localStorage.setItem(preference, "1");
    if (opt === "on") localStorage.removeItem(preference);
    if (localStorage.getItem(preference)) return;
  } catch {
    // Do not collect if the browser cannot remember an opt-out.
    return;
  }
  if (opt === "off" || navigator.globalPrivacyControl === true ||
      [navigator.doNotTrack, window.doNotTrack].some((value) => ["1", "yes"].includes(value))) return;

  const payload = {
    website: settings.websiteId,
    hostname: page.hostname,
    url: page.pathname,
    title: document.title,
  };
  if (document.referrer) {
    const referrer = new URL(document.referrer);
    if (["https:", "http:"].includes(referrer.protocol) && referrer.origin !== page.origin)
      payload.referrer = referrer.origin;
  }

  const recorded = new Set();
  let pending = [payload];
  let send;
  function track(name, key = name) {
    if (recorded.has(key) || document.visibilityState === "hidden") return;
    recorded.add(key);
    const event = { ...payload, name };
    if (send) send(event);
    else pending?.push(event);
  }
  window.siteAnalytics = { track };

  const tracker = document.createElement("script");
  tracker.src = settings.trackerUrl;
  tracker.referrerPolicy = "no-referrer";
  tracker.dataset.websiteId = settings.websiteId;
  tracker.dataset.domains = page.hostname;
  tracker.dataset.autoTrack = "false";
  tracker.dataset.doNotTrack = "true";
  tracker.dataset.excludeSearch = "true";
  tracker.dataset.excludeHash = "true";
  tracker.addEventListener("load", () => {
    let queue = Promise.resolve();
    send = (entry) => {
      // Send the pageview first so subsequent events reuse the tracker session.
      queue = queue.then(() => window.umami?.track(entry)).catch(() => {});
    };
    for (const entry of pending) send(entry);
    pending = null;
  }, { once: true });
  tracker.addEventListener("error", () => { pending = null; }, { once: true });
  document.head.append(tracker);

  function trackLink(event) {
    if (event.type === "auxclick" && event.button !== 1) return;
    const link = event.target.closest("a[data-analytics-event]");
    if (link) track(link.dataset.analyticsEvent);
  }
  document.addEventListener("click", trackLink);
  document.addEventListener("auxclick", trackLink);

  const passages = document.querySelectorAll("#yue-reader > .passage");
  const letter = document.querySelector(".letter-reading .letter-text");
  const start = passages[0] || letter;
  const end = passages[passages.length - 1] || letter;
  if (!start || !end) return;

  function readingDepth() {
    const top = start.getBoundingClientRect().top;
    const bottom = end.getBoundingClientRect().bottom;
    return (innerHeight - top) / (bottom - top) * 100;
  }

  // Measure the literary text area. Skip thresholds already above the fold
  // on entry, including when opening a direct link deep in the rhapsody.
  let previous;
  let scrollTop;
  let frame;
  const thresholds = [25, 50, 75, 100];
  function resetProgress() {
    scrollTop = window.scrollY;
    previous = readingDepth();
  }
  window.addEventListener("pageshow", resetProgress);
  window.addEventListener("resize", resetProgress);
  window.addEventListener("scroll", () => {
    if (frame) return;
    frame = requestAnimationFrame(() => {
      frame = null;
      const depth = readingDepth();
      if (window.scrollY > scrollTop && document.visibilityState === "visible") {
        for (const threshold of thresholds) {
          if (previous < threshold && depth >= threshold)
            track(`reading-progress-${threshold}`);
        }
      }
      previous = depth;
      scrollTop = window.scrollY;
    });
  }, { passive: true });
})();
