// The lesson's document: one scrolling page of numbered sections (section 1 is the title and introduction), with a
// section select, previous/next buttons, and links that open other lessons, code files and animations in the app.

// Ids inside a document have this prefix (see services/documents.py).
const ID_PREFIX = "doc-";
// A section counts as the current one once its top is this close to the top of the page.
const CURRENT_MARGIN_PX = 80;
const SAVE_DELAY_MS = 200;
const LINE_PX = 60;

export class DocumentViewer {
  /**
   * @param {{scroller: HTMLElement, content: HTMLElement, counter: HTMLElement, prevButton: HTMLButtonElement,
   *          nextButton: HTMLButtonElement, sectionSelect: HTMLSelectElement,
   *          onMove: (section: number, offset: number) => void, onLesson: (slug: string, anchor: string) => void,
   *          onCode: (number: number) => void, onAnimation: (number: number) => void}} parts
   */
  constructor(parts) {
    Object.assign(this, parts);
    this.sections = [];
    this.elements = [];
    this.section = 1;
    // Where the page was sent (a section, an anchor); kept in place while images load, until the student scrolls.
    this.target = null;
    this.moveTimer = 0;

    this.prevButton.addEventListener("click", () => this.prev());
    this.nextButton.addEventListener("click", () => this.next());
    this.sectionSelect.addEventListener("change", () => this.show(Number(this.sectionSelect.value)));
    this.scroller.addEventListener("scroll", () => this.onScroll(), { passive: true });
    for (const type of ["wheel", "touchmove", "pointerdown"]) {
      this.scroller.addEventListener(type, () => (this.target = null), { passive: true });
    }
    this.content.addEventListener("click", (event) => this.onClick(event));
    // An image or an opened <details> changes the heights above the target. "load" doesn't bubble, so capture it.
    this.content.addEventListener("load", () => this.settle(), true);
    new ResizeObserver(() => this.settle()).observe(this.content);
  }

  /** Show a lesson's document ({sections: [{number, title}], html}, or null) at a section, or at an anchor. */
  load(doc, { section = 1, offset = 0, anchor = "" } = {}) {
    clearTimeout(this.moveTimer);
    this.sections = doc?.sections ?? [];
    // The HTML is the course's own Markdown, rendered by the backend.
    this.content.innerHTML = doc?.html ?? '<p class="document-empty">This document could not be read.</p>';
    this.elements = [...this.content.querySelectorAll(".doc-section")];
    this.sectionSelect.replaceChildren(...this.sections.map(({ number, title }) => new Option(title, String(number))));
    this.sectionSelect.disabled = this.sections.length === 0;
    this.scroller.scrollTop = 0;
    if (!anchor || !this.showAnchor(anchor)) this.show(section, offset);
  }

  /** Go to a section, `offset` pixels below its top. */
  show(section, offset = 0) {
    if (!this.elements.length) {
      this.setSection(1);
      return;
    }
    const number = Math.min(Math.max(1, Math.trunc(section) || 1), this.elements.length);
    this.target = { element: this.elements[number - 1], offset };
    this.settle();
    this.setSection(number);
    this.onMove(number, offset);
  }

  /** Go to a heading by its anchor; false if the document has no such heading. */
  showAnchor(anchor) {
    const element = document.getElementById(ID_PREFIX + anchor);
    const section = element?.closest(".doc-section");
    if (!section || !this.content.contains(element)) return false;
    // An anchor inside a closed <details> has no position yet.
    for (let box = element.closest("details"); box; box = box.parentElement.closest("details")) box.open = true;
    const offset = element.getBoundingClientRect().top - section.getBoundingClientRect().top;
    this.target = { element, offset: 0 };
    this.settle();
    this.setSection(Number(section.dataset.section));
    this.onMove(this.section, Math.max(0, Math.round(offset)));
    return true;
  }

  next() {
    if (this.section < this.elements.length) this.show(this.section + 1);
  }

  prev() {
    // Like a music player's "previous": first back to this section's top, then to the one before.
    const top = this.elements[this.section - 1]?.getBoundingClientRect().top - this.scroller.getBoundingClientRect().top;
    const pastTop = this.target === null && top < -CURRENT_MARGIN_PX;
    if (pastTop) this.show(this.section);
    else if (this.section > 1) this.show(this.section - 1);
  }

  /** Scroll with the keyboard: by lines, by pages, or to an end. */
  scroll(kind) {
    this.target = null;
    const page = this.scroller.clientHeight * 0.9;
    const steps = { lineUp: -LINE_PX, lineDown: LINE_PX, pageUp: -page, pageDown: page };
    if (kind in steps) this.scroller.scrollBy({ top: steps[kind] });
    else this.scroller.scrollTo({ top: kind === "start" ? 0 : this.scroller.scrollHeight });
  }

  /** Keep the target at the top of the page. */
  settle() {
    if (this.target === null) return;
    const { element, offset } = this.target;
    // The start of the document keeps the margin above its title.
    if (element === this.elements[0] && offset <= 0) {
      this.scroller.scrollTop = 0;
      return;
    }
    const top = element.getBoundingClientRect().top - this.scroller.getBoundingClientRect().top;
    this.scroller.scrollTop += top + offset;
  }

  onScroll() {
    if (this.target !== null || !this.elements.length) return;
    const edge = this.scroller.getBoundingClientRect().top;
    const tops = this.elements.map((element) => element.getBoundingClientRect().top - edge);
    // At the very top or bottom it is the first or last section, however short it is.
    const { scrollTop, scrollHeight, clientHeight } = this.scroller;
    let index = Math.max(0, tops.findLastIndex((top) => top <= CURRENT_MARGIN_PX));
    if (scrollTop <= 1) index = 0;
    else if (scrollTop + clientHeight >= scrollHeight - 1) index = tops.length - 1;
    this.setSection(index + 1);
    clearTimeout(this.moveTimer);
    this.moveTimer = setTimeout(() => this.onMove(index + 1, Math.round(-tops[index])), SAVE_DELAY_MS);
  }

  setSection(number) {
    this.section = number;
    const total = this.sections.length;
    this.counter.textContent = total ? `${number} / ${total}` : "– / –";
    this.sectionSelect.value = String(number);
    this.prevButton.disabled = total === 0;
    this.nextButton.disabled = number >= total;
  }

  onClick(event) {
    const link = event.target.closest("a");
    // A modified click opens a new browser tab as usual.
    if (link === null || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    const { lesson, anchor, code, animation } = link.dataset;
    if (lesson !== undefined) this.onLesson(lesson, anchor ?? "");
    else if (code !== undefined) this.onCode(Number(code));
    else if (animation !== undefined) this.onAnimation(Number(animation));
    else return;
    event.preventDefault();
  }
}
