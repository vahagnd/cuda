// Mock Exam page: the chapter list (one chapter per day with questions) and the chosen chapter's questions.
// Multiple-choice questions are graded at once; written ones show a model answer and the student marks themselves.
// URL: #/<lesson_slug>. Answers are kept in localStorage (progress.js, "cuda.exam").

import { fetchExam, fetchExamChapter } from "./api.js";
import { renderMarkup } from "./markup.js";
import { confirmDialog } from "./dialog.js";
import * as progress from "./progress.js";
import { setTabsLesson } from "./tabs.js";

const $ = (id) => document.getElementById(id);

const ui = {
  chapterList: $("chapter-list"),
  score: $("exam-score"),
  main: $("exam-main"),
  title: $("chapter-title"),
  meta: $("chapter-meta"),
  reset: $("reset-chapter"),
  questions: $("question-list"),
  prev: $("prev-chapter"),
  next: $("next-chapter"),
  help: $("help-dialog"),
};

const state = {
  chapters: [],
  chapter: null,
  // Increases on every chapter switch, so a slow response for an older switch is dropped.
  openToken: 0,
};

const LETTERS = "ABCDEF";

/** Where the main app opens a lesson's document at a section, in one reused tab. */
const sectionUrl = (slug, section) => `/#/${encodeURIComponent(slug)}//${section}`;

function el(tag, className = "", text = "") {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text) node.textContent = text;
  return node;
}

function markup(className, source) {
  const node = el("div", `markup ${className}`.trim());
  node.innerHTML = renderMarkup(source); // escaped by renderMarkup
  return node;
}

function button(text, className, onClick) {
  const node = el("button", `icon-button ${className}`.trim(), text);
  node.type = "button";
  node.addEventListener("click", onClick);
  return node;
}

// ---------- Chapter list and score ----------

function renderScore() {
  let answered = 0;
  let correct = 0;
  let total = 0;
  for (const chapter of state.chapters) {
    const counts = progress.countAnswers(chapter.slug, chapter.question_count);
    answered += counts.answered;
    correct += counts.correct;
    total += chapter.question_count;
  }
  ui.score.textContent = `Score ${correct} / ${total} · ${answered} answered`;
}

function renderChapterList() {
  const items = state.chapters.map((chapter, index) => {
    const item = el("li");
    item.classList.toggle("current", chapter.slug === state.chapter?.slug);
    item.classList.toggle("first-part", index === 0 || state.chapters[index - 1].group !== chapter.group);

    const row = el("button", "item");
    row.type = "button";
    row.title = chapter.source_name ? `${chapter.name}\n${chapter.source_name}` : chapter.name;
    row.addEventListener("click", () => openChapter(chapter.slug));

    const { answered, correct } = progress.countAnswers(chapter.slug, chapter.question_count);
    const meta = el("span", "meta");
    if (answered === 0) {
      meta.textContent = `${chapter.question_count} q`;
      meta.title = `${chapter.question_count} questions, none answered yet`;
    } else {
      meta.textContent = `${correct} / ${chapter.question_count}`;
      meta.title = `${correct} correct, ${answered} of ${chapter.question_count} answered`;
      meta.classList.toggle("finished", answered === chapter.question_count);
      meta.classList.toggle("done", correct === chapter.question_count);
    }
    row.append(el("span", "number", chapter.label), el("span", "title", chapter.title), meta);
    item.append(row);
    return item;
  });
  ui.chapterList.replaceChildren(...items);
  ui.chapterList.querySelector(".current")?.scrollIntoView({ block: "nearest" });
}

function refreshCounts() {
  renderChapterList();
  renderScore();
  renderChapterMeta();
}

// ---------- Questions ----------

function renderChapterMeta() {
  const chapter = state.chapter;
  if (chapter === null) return;
  const total = chapter.questions.length;
  const choices = chapter.questions.filter((question) => question.type === "choice").length;
  const { answered, correct } = progress.countAnswers(chapter.slug, total);
  const parts = [`${total} questions`, ...(choices ? [`${choices} multiple choice, ${total - choices} written`] : [])];
  if (answered) parts.push(`${correct} correct of ${answered} answered`);
  ui.meta.textContent = parts.join(" · ");
}

function resultBadge(ok) {
  if (ok === undefined) return null;
  return el("span", `q-result ${ok ? "correct" : "wrong"}`, ok ? "✓ Correct" : "✗ Wrong");
}

function questionHead(question, answer) {
  const head = el("div", "q-head");
  head.append(
    el("span", "q-number", `${question.number} / ${state.chapter.questions.length}`),
    el("span", "q-kind", question.type === "choice" ? "Multiple choice" : "Written"),
  );
  if (question.section) {
    const link = el("a", "q-section", `${question.section_title} ↗`);
    link.href = sectionUrl(state.chapter.slug, question.section);
    link.target = "cuda-lessons";
    link.title = "Open this section of the lesson in the lessons tab";
    head.append(link);
  }
  const badge = resultBadge(answer.ok);
  if (badge) head.append(badge);
  return head;
}

function renderChoice(question, answer, card) {
  const chosen = answer.c;
  const options = el("div", "options");
  question.options.forEach((option, index) => {
    const row = el("button", "option");
    row.type = "button";
    row.disabled = chosen !== undefined;
    if (chosen !== undefined) {
      row.classList.toggle("right", index === question.answer);
      row.classList.toggle("wrong-choice", index === chosen && index !== question.answer);
      row.classList.toggle("chosen", index === chosen);
    }
    row.append(el("span", "letter", LETTERS[index]), markup("", option));
    row.addEventListener("click", () => answerQuestion(question, { c: index, ok: index === question.answer }));
    options.append(row);
  });
  card.append(options);

  if (chosen === undefined) return;
  const feedback = el("div", `feedback ${answer.ok ? "correct" : "wrong"}`);
  feedback.append(
    el(
      "p",
      "feedback-title",
      answer.ok ? "Correct." : `Not quite. The answer is ${LETTERS[question.answer]}.`,
    ),
  );
  if (question.explanation) feedback.append(markup("", question.explanation));
  const actions = el("div", "q-actions");
  actions.append(button("Try again", "", () => answerQuestion(question, { c: undefined, ok: undefined })));
  feedback.append(actions);
  card.append(feedback);
}

function renderOpen(question, answer, card) {
  const text = el("textarea", "answer-box");
  text.placeholder = "Write your answer here, or on paper (kept in this browser)…";
  text.value = answer.a ?? "";
  text.rows = 5;
  text.spellcheck = false;
  let saveTimer = 0;
  text.addEventListener("input", () => {
    clearTimeout(saveTimer);
    saveTimer = setTimeout(() => progress.updateAnswer(state.chapter.slug, question.number, { a: text.value || undefined }), 300);
  });
  card.append(text);

  const actions = el("div", "q-actions");
  if (!answer.s) {
    actions.append(button("Show model answer", "primary", () => answerQuestion(question, { s: true })));
    card.append(actions);
    return;
  }

  const model = el("div", "model-answer");
  model.append(el("p", "feedback-title", "Model answer"), markup("", question.answer));
  card.append(model);

  const mark = el("div", "q-actions self-mark");
  mark.append(el("span", "self-mark-label", "How did you do?"));
  const got = button("✓ Got it", "mark good", () => answerQuestion(question, { ok: true }));
  const missed = button("✗ Missed it", "mark bad", () => answerQuestion(question, { ok: false }));
  got.setAttribute("aria-pressed", String(answer.ok === true));
  missed.setAttribute("aria-pressed", String(answer.ok === false));
  mark.append(got, missed, button("Hide answer", "push-right", () => answerQuestion(question, { s: undefined, ok: undefined })));
  card.append(mark);
}

function renderQuestion(question) {
  const answer = progress.getAnswer(state.chapter.slug, question.number);
  const card = el("li", "question");
  card.dataset.number = question.number;
  if (answer.ok !== undefined) card.classList.add(answer.ok ? "correct" : "wrong");
  card.append(questionHead(question, answer), markup("q-text", question.question));
  if (question.type === "choice") renderChoice(question, answer, card);
  else renderOpen(question, answer, card);
  return card;
}

function answerQuestion(question, change) {
  progress.updateAnswer(state.chapter.slug, question.number, change);
  const old = ui.questions.querySelector(`.question[data-number="${question.number}"]`);
  old?.replaceWith(renderQuestion(question));
  refreshCounts();
}

// ---------- Chapters ----------

function renderSteps() {
  const index = state.chapters.findIndex((chapter) => chapter.slug === state.chapter?.slug);
  const prev = state.chapters[index - 1];
  const next = state.chapters[index + 1];
  ui.prev.hidden = !prev;
  ui.next.hidden = !next;
  if (prev) ui.prev.querySelector("span").textContent = prev.name;
  if (next) ui.next.querySelector("span").textContent = next.name;
}

function stepChapter(direction) {
  const index = state.chapters.findIndex((chapter) => chapter.slug === state.chapter?.slug);
  const target = state.chapters[index + direction];
  if (target) openChapter(target.slug);
}

async function openChapter(slug) {
  const token = ++state.openToken;
  let chapter;
  try {
    chapter = await fetchExamChapter(slug);
  } catch (error) {
    console.error(error);
    ui.title.textContent = "Could not load this chapter. Is the server running?";
    return;
  }
  if (token !== state.openToken) return;

  state.chapter = chapter;
  progress.saveLastChapter(slug);
  document.title = `${chapter.name} · Mock Exam`;
  if (location.hash !== `#/${slug}`) history.replaceState(null, "", `#/${slug}`);

  ui.title.textContent = chapter.name;
  ui.title.title = chapter.source_name ?? "";
  setTabsLesson(slug);
  ui.questions.replaceChildren(...chapter.questions.map(renderQuestion));
  renderSteps();
  refreshCounts();
  ui.main.scrollTop = 0;
}

// ---------- Start ----------

function isFormField(target) {
  return target instanceof HTMLTextAreaElement || target instanceof HTMLInputElement || target?.isContentEditable;
}

async function start() {
  $("help-button").addEventListener("click", () => ui.help.showModal());
  ui.prev.addEventListener("click", () => stepChapter(-1));
  ui.next.addEventListener("click", () => stepChapter(1));
  ui.reset.addEventListener("click", async () => {
    if (state.chapter === null) return;
    const confirmed = await confirmDialog({
      title: "Reset chapter?",
      message: `This clears your answers in ${state.chapter.name}.`,
      confirmLabel: "Clear answers",
      danger: true,
    });
    if (!confirmed || state.chapter === null) return;
    progress.clearAnswers(state.chapter.slug);
    ui.questions.replaceChildren(...state.chapter.questions.map(renderQuestion));
    refreshCounts();
  });

  document.addEventListener("keydown", (event) => {
    if (event.defaultPrevented || event.metaKey || event.altKey || event.ctrlKey) return;
    if (isFormField(event.target) || document.querySelector("dialog[open]")) return;
    let action = null;
    if (event.key === "ArrowLeft" && !event.shiftKey) action = () => stepChapter(-1);
    else if (event.key === "ArrowRight" && !event.shiftKey) action = () => stepChapter(1);
    else if (event.key === "?") action = () => ui.help.showModal();
    if (action === null) return;
    event.preventDefault();
    action();
  });

  window.addEventListener("hashchange", () => {
    const slug = decodeURIComponent(location.hash.replace(/^#\/?/, "").split("/")[0]);
    if (slug && slug !== state.chapter?.slug && state.chapters.some((chapter) => chapter.slug === slug)) {
      openChapter(slug);
    }
  });

  try {
    state.chapters = (await fetchExam()).items;
  } catch (error) {
    console.error(error);
    ui.chapterList.firstElementChild.textContent = "Could not load the mock exam. Is the server running?";
    return;
  }
  if (!state.chapters.length) {
    ui.chapterList.firstElementChild.textContent = "No questions yet.";
    return;
  }
  renderChapterList();
  renderScore();

  const known = (slug) => state.chapters.some((chapter) => chapter.slug === slug);
  const fromHash = decodeURIComponent(location.hash.replace(/^#\/?/, "").split("/")[0]);
  const last = progress.getLastChapter();
  await openChapter(known(fromHash) ? fromHash : known(last) ? last : state.chapters[0].slug);
}

start();
