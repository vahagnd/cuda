// Prerequisites page: the topic list and the chosen topic with its self-check questions.
// URL: #/<topic key>. The "I know this" marks are kept in localStorage (progress.js, "cuda.prerequisites").

import { fetchPrerequisites } from "./api.js";
import { renderMarkup } from "./markup.js";
import * as progress from "./progress.js";
import "./tabs.js"; // the tabs' order

const $ = (id) => document.getElementById(id);

const ui = {
  list: $("topic-list"),
  count: $("known-count"),
  main: $("topic-main"),
  topic: $("topic"),
  title: $("topic-title"),
  meta: $("topic-meta"),
  known: $("known-toggle"),
  text: $("topic-text"),
  checks: $("checks"),
  checkList: $("check-list"),
  prev: $("prev-topic"),
  next: $("next-topic"),
  help: $("help-dialog"),
};

const LEVELS = { must: "Must have", helpful: "Helpful" };

const state = { topics: [], index: -1 };

function el(tag, className = "", text = "") {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text) node.textContent = text;
  return node;
}

function markup(source) {
  const node = el("div", "markup");
  node.innerHTML = renderMarkup(source); // escaped by renderMarkup
  return node;
}

// ---------- Topic list and known marks ----------

function renderList() {
  const items = [];
  state.topics.forEach((topic, index) => {
    if (topic.level !== state.topics[index - 1]?.level) items.push(el("li", "topic-group", LEVELS[topic.level]));
    const item = el("li", index === state.index ? "current" : "");
    const row = el("button", "item");
    row.type = "button";
    row.title = topic.title;
    if (index === state.index) row.setAttribute("aria-current", "true");
    row.addEventListener("click", () => openTopic(index));
    const known = progress.isTopicKnown(topic.key);
    const meta = el("span", "meta done", known ? "✓" : "");
    if (known) meta.setAttribute("aria-label", "known");
    row.append(el("span", "number", String(index + 1)), el("span", "title", topic.title), meta);
    item.append(row);
    items.push(item);
  });
  ui.list.replaceChildren(...items);
  ui.list.querySelector(".current")?.scrollIntoView({ block: "nearest" });
}

function renderKnown() {
  const known = state.topics.filter((topic) => progress.isTopicKnown(topic.key)).length;
  ui.count.textContent = `${known} / ${state.topics.length} known`;
  ui.known.setAttribute("aria-pressed", String(progress.isTopicKnown(state.topics[state.index].key)));
  renderList();
}

function toggleKnown() {
  const { key } = state.topics[state.index];
  progress.setTopicKnown(key, !progress.isTopicKnown(key));
  renderKnown();
}

// ---------- The topic ----------

function renderMeta(topic) {
  ui.meta.replaceChildren(LEVELS[topic.level]);
  topic.lessons.forEach((lesson, index) => {
    const link = el("a", "topic-meta-link", lesson.label ? `Day ${lesson.label}` : lesson.name);
    link.href = `/#/${encodeURIComponent(lesson.slug)}`;
    link.target = "cuda-lessons";
    link.title = `${lesson.name}\nOpens in the lessons tab`;
    ui.meta.append(index === 0 ? " · used in " : ", ", link);
  });
}

function renderCheck(check) {
  const card = el("li", "question");
  const answer = el("details", "check-answer");
  answer.append(el("summary", "", "Answer"), markup(check.answer));
  card.append(markup(check.question), answer);
  return card;
}

function renderStep(button, topic) {
  button.hidden = !topic;
  if (topic) button.querySelector("span").textContent = topic.title;
}

function openTopic(index) {
  const topic = state.topics[index];
  if (!topic) return;
  state.index = index;
  progress.saveLastTopic(topic.key);
  document.title = `${topic.title} · Prerequisites`;
  if (location.hash !== `#/${topic.key}`) history.replaceState(null, "", `#/${topic.key}`);

  ui.title.textContent = topic.title;
  renderMeta(topic);
  ui.text.innerHTML = renderMarkup(topic.text); // escaped by renderMarkup
  ui.checks.hidden = !topic.checks.length;
  ui.checkList.replaceChildren(...topic.checks.map(renderCheck));
  renderStep(ui.prev, state.topics[index - 1]);
  renderStep(ui.next, state.topics[index + 1]);
  renderKnown();
  ui.topic.hidden = false;
  ui.main.scrollTop = 0;
}

// ---------- Start ----------

const indexOfKey = (key) => state.topics.findIndex((topic) => topic.key === key);
const indexFromHash = () => indexOfKey(location.hash.replace(/^#\/?/, ""));

function onKeydown(event) {
  if (event.defaultPrevented || event.metaKey || event.altKey || event.ctrlKey) return;
  if (document.querySelector("dialog[open]")) return;
  let action = null;
  if (event.key === "ArrowLeft" && !event.shiftKey) action = () => openTopic(state.index - 1);
  else if (event.key === "ArrowRight" && !event.shiftKey) action = () => openTopic(state.index + 1);
  else if ((event.key === "k" || event.key === "K") && !event.repeat) action = toggleKnown;
  else if (event.key === "?") action = () => ui.help.showModal();
  if (action === null) return;
  event.preventDefault();
  action();
}

async function start() {
  $("help-button").addEventListener("click", () => ui.help.showModal());
  try {
    state.topics = (await fetchPrerequisites()).items;
  } catch (error) {
    console.error(error);
    ui.list.firstElementChild.textContent = "Could not load the prerequisites. Is the server running?";
    return;
  }
  if (!state.topics.length) {
    ui.list.firstElementChild.textContent = "No topics yet.";
    return;
  }
  ui.prev.addEventListener("click", () => openTopic(state.index - 1));
  ui.next.addEventListener("click", () => openTopic(state.index + 1));
  ui.known.addEventListener("click", toggleKnown);
  document.addEventListener("keydown", onKeydown);
  window.addEventListener("hashchange", () => {
    const index = indexFromHash();
    if (index !== state.index) openTopic(index);
  });
  openTopic([indexFromHash(), indexOfKey(progress.getLastTopic()), 0].find((index) => index >= 0));
}

start();
