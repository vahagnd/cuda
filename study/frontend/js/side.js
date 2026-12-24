// The left panel's tabs: Video, Code (the day's source files) and Animations (interactive pages in a sandboxed
// frame). A tab is hidden when the lesson has nothing for it; the chosen tab is remembered across lessons.

import { animationUrl, fetchCode } from "./api.js";
import { getSideTab, saveSideTab } from "./progress.js";

const TABS = ["video", "code", "animations"];
const COPIED_MS = 1500;

const $ = (id) => document.getElementById(id);

export class SidePanel {
  /** @param {HTMLElement} panel the left panel; its data-tab and .no-media drive the layout in app.css */
  constructor(panel) {
    this.panel = panel;
    this.lesson = null;
    this.tab = "video";
    this.code = { select: $("code-select"), view: $("code-view"), copy: $("code-copy"), text: "", shown: null };
    this.animation = { select: $("animation-select"), frame: $("animation-frame"), link: $("animation-open"), shown: null };

    for (const tab of TABS) {
      $(`side-${tab}`).addEventListener("click", (event) => {
        event.currentTarget.blur(); // hand the keyboard back to the shortcuts
        this.choose(tab);
      });
    }
    this.code.select.addEventListener("change", () => {
      this.code.select.blur();
      this.openCode(Number(this.code.select.value));
    });
    this.animation.select.addEventListener("change", () => {
      this.animation.select.blur();
      this.openAnimation(Number(this.animation.select.value));
    });
    this.code.copy.addEventListener("click", () => this.copyCode());
  }

  /** Fill the tabs for a lesson and show the remembered one, or the first that has something. */
  load(lesson) {
    this.lesson = lesson;
    this.code.shown = this.animation.shown = null;
    this.setFrame(null);
    this.fill(this.code.select, lesson.code_files);
    this.fill(this.animation.select, lesson.animations);
    for (const tab of TABS) $(`side-${tab}`).hidden = !this.has(tab);
    const available = TABS.filter((tab) => this.has(tab));
    this.panel.classList.toggle("no-media", available.length === 0);
    const saved = getSideTab();
    this.show(available.includes(saved) ? saved : (available[0] ?? "video"));
  }

  fill(select, files) {
    select.replaceChildren(...files.map(({ number, name }) => new Option(name, String(number))));
    select.disabled = files.length < 2;
  }

  has(tab) {
    if (tab === "video") return this.lesson.videos.length > 0;
    return (tab === "code" ? this.lesson.code_files : this.lesson.animations).length > 0;
  }

  /** The student picked a tab: show and remember it. */
  choose(tab) {
    if (this.lesson === null || !this.has(tab)) return;
    saveSideTab(tab);
    this.show(tab);
  }

  /** The next tab that has something, after the current one. */
  step() {
    const available = TABS.filter((tab) => this.lesson !== null && this.has(tab));
    if (available.length > 1) this.choose(available[(available.indexOf(this.tab) + 1) % available.length]);
  }

  show(tab) {
    this.tab = tab;
    this.panel.dataset.tab = tab;
    for (const name of TABS) {
      $(`side-${name}`).setAttribute("aria-selected", String(name === tab));
      $(`${name}-tools`).hidden = name !== tab;
    }
    this.code.view.hidden = tab !== "code";
    this.animation.frame.hidden = tab !== "animations";
    // Loaded only when first looked at.
    if (tab === "code" && this.code.shown === null) this.openCode(1);
    if (tab === "animations" && this.animation.shown === null) this.openAnimation(1);
  }

  async openCode(number) {
    const { lesson, code } = this;
    code.shown = number;
    code.select.value = String(number);
    if (this.tab !== "code") this.choose("code");
    code.text = "";
    code.copy.disabled = true;
    code.view.textContent = "Loading…";
    let file;
    try {
      file = await fetchCode(lesson.slug, number);
    } catch (error) {
      console.error(error);
      if (this.lesson === lesson && code.shown === number) code.view.textContent = "Could not load this file.";
      return;
    }
    // Another file or lesson was opened meanwhile.
    if (this.lesson !== lesson || code.shown !== number) return;
    code.text = file.text;
    code.copy.disabled = false;
    const lines = file.text.replace(/\n$/, "").split("\n").length;
    const numbers = document.createElement("span");
    numbers.className = "line-numbers";
    numbers.setAttribute("aria-hidden", "true");
    numbers.textContent = Array.from({ length: lines }, (_, index) => index + 1).join("\n");
    const source = document.createElement("code");
    source.innerHTML = file.html; // escaped and highlighted by the backend
    code.view.replaceChildren(numbers, source);
    code.view.scrollTo(0, 0);
  }

  openAnimation(number) {
    const { animation } = this;
    animation.shown = number;
    animation.select.value = String(number);
    if (this.tab !== "animations") this.choose("animations");
    const url = animationUrl(this.lesson.slug, number);
    animation.link.href = url;
    this.setFrame(url);
  }

  /** Put in a new frame each time: changing the src of one would add an entry to the browser's Back history. */
  setFrame(url) {
    const frame = this.animation.frame.cloneNode();
    if (url === null) frame.removeAttribute("src");
    else frame.src = url;
    this.animation.frame.replaceWith(frame);
    this.animation.frame = frame;
  }

  async copyCode() {
    const { copy, text } = this.code;
    copy.blur();
    try {
      await navigator.clipboard.writeText(text);
      copy.textContent = "Copied";
    } catch {
      copy.textContent = "Can't copy";
    }
    setTimeout(() => (copy.textContent = "Copy"), COPIED_MS);
  }
}
