// The view tabs in the top bar of every page: Lessons | Mock Exam | Prerequisites.
// Each tab is a plain link to its page. setTabsLesson(slug) points the other pages' tabs at the same day:
// the lessons at /#/<slug> (the day's remembered video and reading position), the other pages at <page>#/<slug> when that
// day has a chapter there, otherwise at the plain page, which reopens its last chapter.
//
// The Prerequisites page has no days: its tab is always the plain page, and it leaves the other tabs as they are.
//
// The tabs can be reordered: drag one along the strip (the browser's own drag and drop), or focus one and press
// Alt+Shift+← / →. The order is saved (progress.js, "cuda.tabOrder") and applied on every page as soon as
// this module loads.

import { fetchExam } from "./api.js";
import * as progress from "./progress.js";

// Each page with chapters: its tab, its file and how to list the days it has chapters for.
const PAGES = [
  { tabId: "exam-tab", file: "exam.html", fetchOverview: fetchExam },
];

let chapterSlugs = null;

/** For each page, the slugs of the days with a chapter there, fetched once per page. */
function loadChapterSlugs() {
  const slugsOf = (request) =>
    request
      .then((overview) => new Set(overview.items.map((item) => item.slug)))
      .catch((error) => {
        console.error(error);
        return new Set();
      });
  chapterSlugs ??= Promise.all(PAGES.map((page) => slugsOf(page.fetchOverview())));
  return chapterSlugs;
}

/** Point the tabs of the other pages at this day. */
export async function setTabsLesson(slug) {
  const encoded = encodeURIComponent(slug);
  const lessonsTab = document.getElementById("lessons-tab");
  if (lessonsTab) lessonsTab.href = `/#/${encoded}`;
  const slugs = await loadChapterSlugs();
  PAGES.forEach((page, index) => {
    const tab = document.getElementById(page.tabId);
    if (tab) tab.href = slugs[index].has(slug) ? `${page.file}#/${encoded}` : page.file;
  });
}

// ---------- Reordering ----------

const strip = document.querySelector(".tabs");

const tabsOf = () => [...strip.querySelectorAll(".tab")];
const saveOrder = () => progress.saveTabOrder(tabsOf().map((tab) => tab.id));

/** Put the tabs in the saved order; tabs the saved order doesn't know keep their place after the known ones. */
function applySavedOrder() {
  const order = progress.getTabOrder();
  if (!Array.isArray(order)) return;
  const rank = (tab) => (order.includes(tab.id) ? order.indexOf(tab.id) : order.length);
  const sorted = tabsOf().sort((a, b) => rank(a) - rank(b));
  strip.append(...sorted);
}

function initReordering() {
  let dragged = null;

  for (const tab of tabsOf()) {
    tab.draggable = true;
    tab.title = `${tab.title ? `${tab.title}\n` : ""}Drag to reorder (or Alt+Shift+← / →)`;
  }

  strip.addEventListener("dragstart", (event) => {
    dragged = event.target.closest?.(".tab") ?? null;
    if (dragged === null) return;
    event.dataTransfer.effectAllowed = "move";
    event.dataTransfer.setData("text/plain", dragged.textContent); // Firefox starts a drag only with some data
    requestAnimationFrame(() => dragged?.classList.add("dragging"));
  });

  strip.addEventListener("dragover", (event) => {
    if (dragged === null) return;
    event.preventDefault(); // allows the drop here
    event.dataTransfer.dropEffect = "move";
    // The dragged tab goes before the first other tab whose middle is right of the pointer.
    const next = tabsOf().find((tab) => {
      if (tab === dragged) return false;
      const box = tab.getBoundingClientRect();
      return event.clientX < box.left + box.width / 2;
    });
    if (next === undefined) {
      if (strip.lastElementChild !== dragged) strip.append(dragged);
    } else if (dragged.nextElementSibling !== next) {
      strip.insertBefore(dragged, next);
    }
  });

  // Dropping on the strip must not open the dragged link.
  strip.addEventListener("drop", (event) => {
    if (dragged !== null) event.preventDefault();
  });

  strip.addEventListener("dragend", () => {
    if (dragged === null) return;
    dragged.classList.remove("dragging");
    dragged = null;
    saveOrder();
  });

  // Keyboard: Alt+Shift+← / → moves the focused tab one place.
  strip.addEventListener("keydown", (event) => {
    const tab = event.target.closest?.(".tab");
    if (!tab || !event.altKey || !event.shiftKey || event.metaKey || event.ctrlKey) return;
    if (event.key === "ArrowLeft" && tab.previousElementSibling) strip.insertBefore(tab, tab.previousElementSibling);
    else if (event.key === "ArrowRight" && tab.nextElementSibling) strip.insertBefore(tab.nextElementSibling, tab);
    else return;
    event.preventDefault();
    event.stopPropagation();
    tab.focus();
    saveOrder();
  });
}

if (strip !== null) {
  applySavedOrder();
  initReordering();
}
