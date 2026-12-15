// The standalone review file uses the same page contents and controls as the static build.
const main = document.querySelector("main");
const templates = [...document.querySelectorAll("template[data-route]")];
const navLinks = [...document.querySelectorAll(".site-nav a")];
const legacy = {
  home: "",
  library: "library",
  letters: "letters",
  journal: "letters",
  sui: "sui",
  reader: "sui/prince-of-yue",
  sons: "sons-of-high-houses",
  music: "music",
  computing: "computing",
};
let renderedRoute;
let restoreLetter;

function showPreviewPage(focusMain) {
  const hash = location.hash.slice(1);
  if (hash === "main") {
    main.focus();
    return;
  }

  const [route, fragment] = hash.startsWith("/")
    ? hash.slice(1).split("?")
    : [legacy[hash] ?? ""];
  const template =
    templates.find((page) => page.dataset.route === route) ?? templates[0];
  if (template !== renderedRoute) {
    main.replaceChildren(template.content.cloneNode(true));
    restoreLetter = setupPage(main, fragment);
    renderedRoute = template;
  }
  document.title = template.dataset.title + " | Katherine Liang";

  const active = navLinks.find(
    (link) => link.hash.slice(2) === template.dataset.active,
  );
  for (const link of navLinks) {
    if (link === active) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  }

  if (focusMain) main.focus({ preventScroll: true });
  if (fragment) {
    const target = document.getElementById(fragment);
    target?.focus({ preventScroll: true });
    target?.scrollIntoView();
    restoreLetter?.(fragment);
  } else {
    window.scrollTo(0, 0);
  }
}

document.querySelector(".skip-link").addEventListener("click", (event) => {
  event.preventDefault();
  main.focus();
});
window.addEventListener("hashchange", () => showPreviewPage(true));
showPreviewPage(false);
