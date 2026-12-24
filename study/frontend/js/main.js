// Entry point: wires the day navigation, the videos, the player, the document, the layout and the keyboard together.
// URL: #/<lesson_slug>/<video number>/<section>, so a reload or a bookmark opens the same place.

import { fetchLesson, fetchLessons } from "./api.js";
import { DocumentViewer } from "./document.js";
import { initKeys } from "./keys.js";
import { initLayout, initVideoResize } from "./layout.js";
import * as progress from "./progress.js";
import { SidePanel } from "./side.js";
import { setTabsLesson } from "./tabs.js";
import { YouTubePlayer } from "./youtube.js";

const $ = (id) => document.getElementById(id);

const APP_TITLE = "CUDA Study";
const NO_VIDEOS_TEXT = "No videos for this day yet";

const ui = {
  lessonProgress: $("lesson-progress"),
  videoEmpty: $("video-empty"),
  prevVideo: $("prev-video"),
  nextVideo: $("next-video"),
  syncToggle: $("sync-toggle"),
  helpDialog: $("help-dialog"),
  lessonList: $("lesson-list"),
  lessonNav: $("lesson-nav"),
  videoSelect: $("video-select"),
  watchedToggle: $("watched-toggle"),
  listToggle: $("list-toggle"),
  videoPanel: document.querySelector(".video-panel"),
};

const state = {
  lessons: [],
  lesson: null,
  videoIndex: 0,
  // Section sync: opening a video jumps the document to its section (video.section).
  sync: true,
  // Increases on every lesson switch, so a slow response for an older switch is dropped.
  openToken: 0,
};

const player = new YouTubePlayer({
  box: $("youtube-box"),
  onEnded: () => playNext(),
  onWatched: () => renderVideos(),
  onError: (message) => {
    ui.videoEmpty.textContent = message;
    ui.videoEmpty.hidden = false;
  },
});

const side = new SidePanel(ui.videoPanel);

const viewer = new DocumentViewer({
  scroller: $("document-scroll"),
  content: $("document"),
  counter: $("section-counter"),
  prevButton: $("prev-section"),
  nextButton: $("next-section"),
  sectionSelect: $("section-select"),
  onMove: (section, offset) => {
    if (state.lesson === null) return;
    progress.saveLessonState(state.lesson.slug, { section, offset });
    updateHash();
  },
  // Links between documents add a history entry, so the browser's Back button returns to where the link was.
  onLesson: (slug, anchor) => {
    history.pushState(null, "", `#/${slug}`);
    if (slug !== state.lesson?.slug) openLesson(slug, { anchor, section: anchor ? 1 : null });
    else if (!anchor || !viewer.showAnchor(anchor)) viewer.show(1);
  },
  onCode: (number) => side.openCode(number),
  onAnimation: (number) => side.openAnimation(number),
});

const currentVideo = () => state.lesson?.videos[state.videoIndex] ?? null;

// ---------- URL hash ----------

function parseHash() {
  const [slug, video, section] = location.hash.replace(/^#\/?/, "").split("/");
  return {
    slug: slug ? decodeURIComponent(slug) : null,
    video: Number(video) || null,
    section: Number(section) || null,
  };
}

function updateHash() {
  if (state.lesson === null) return;
  const hash = `#/${state.lesson.slug}/${currentVideo()?.number ?? ""}/${viewer.section}`;
  if (location.hash !== hash) history.replaceState(null, "", hash);
}

// ---------- Rendering ----------

/** A video length as "4:24" or "1:02:05". */
function formatTime(seconds) {
  const whole = Math.max(0, Math.floor(seconds));
  const hours = Math.floor(whole / 3600);
  const minutes = Math.floor((whole % 3600) / 60);
  const secs = String(whole % 60).padStart(2, "0");
  return hours > 0 ? `${hours}:${String(minutes).padStart(2, "0")}:${secs}` : `${minutes}:${secs}`;
}

/** A lesson length as "42 min" or "1 h 05 min". */
function formatLessonLength(seconds) {
  const minutes = Math.round(seconds / 60);
  if (minutes < 60) return `${minutes} min`;
  return `${Math.floor(minutes / 60)} h ${String(minutes % 60).padStart(2, "0")} min`;
}

/** The top bar: "2 / 3 watched · 14 min · 5 min left", or the section count of a lesson without videos. */
function renderLessonProgress() {
  const { slug, videos, document: doc } = state.lesson;
  if (!videos.length) {
    ui.lessonProgress.textContent = doc ? `${doc.sections.length} sections` : "";
    return;
  }
  const watched = progress.countWatched(slug, videos.map((video) => video.number));
  let total = 0;
  let left = 0;
  for (const video of videos) {
    const duration = video.duration ?? 0;
    const saved = progress.getVideoState(slug, video.number);
    total += duration;
    // Watched videos count as done; a started one counts what is left of it.
    if (!saved.w) left += Math.max(0, duration - Math.min(saved.t, duration));
  }
  const parts = [`${watched} / ${videos.length} watched`];
  if (total > 0) parts.push(formatLessonLength(total));
  if (left > 0 && left < total) parts.push(`${formatLessonLength(left)} left`);
  ui.lessonProgress.textContent = parts.join(" · ");
}

function videoTooltip(video) {
  const tip = video.channel ? `${video.title} · ${video.channel} (YouTube)` : video.title;
  return tip;
}

/** Videos are numbered 1..video_count, so a lesson's watched count needs no fetch. */
function watchedCount(lesson) {
  const numbers = Array.from({ length: lesson.video_count }, (_, index) => index + 1);
  return progress.countWatched(lesson.slug, numbers);
}

function renderLessonList() {
  const items = state.lessons.map((lesson, index) => {
    const item = document.createElement("li");
    item.classList.toggle("current", lesson.slug === state.lesson?.slug);
    item.classList.toggle("first-part", index === 0 || state.lessons[index - 1].group !== lesson.group);

    const button = document.createElement("button");
    button.type = "button";
    button.className = "item";
    button.title = lesson.source_name ? `${lesson.name}\n${lesson.source_name}` : lesson.name;
    if (lesson.slug === state.lesson?.slug) button.setAttribute("aria-current", "true");
    button.addEventListener("click", () => {
      button.blur(); // hand the keyboard back to the shortcuts
      if (lesson.slug !== state.lesson?.slug) openLesson(lesson.slug);
    });

    const number = document.createElement("span");
    number.className = "number";
    number.textContent = lesson.label;
    const title = document.createElement("span");
    title.className = "title";
    title.textContent = lesson.title;
    // Videos: "▶ 2" while some are unwatched, a green ✓ once all are watched, nothing without videos.
    const meta = document.createElement("span");
    meta.className = "meta";
    if (lesson.video_count > 0) {
      const watched = watchedCount(lesson);
      const done = watched === lesson.video_count;
      meta.classList.toggle("done", done);
      meta.textContent = done ? "✓" : `▶ ${lesson.video_count}`;
      meta.title = `${watched} / ${lesson.video_count} videos watched`;
    }
    button.append(number, title, meta);
    item.append(button);
    return item;
  });
  ui.lessonList.replaceChildren(...items);
  ui.lessonList.querySelector(".current")?.scrollIntoView({ block: "nearest" });
}

function renderVideoSelect() {
  const { slug, videos } = state.lesson;
  if (!videos.length) {
    ui.videoSelect.replaceChildren(new Option(NO_VIDEOS_TEXT));
    ui.videoSelect.disabled = true;
    ui.videoSelect.title = "";
    ui.videoSelect.classList.remove("other-channel");
    ui.watchedToggle.disabled = true;
    ui.watchedToggle.setAttribute("aria-pressed", "false");
    ui.watchedToggle.title = "No video";
    return;
  }
  ui.videoSelect.replaceChildren(
    ...videos.map((video, index) => {
      const saved = progress.getVideoState(slug, video.number);
      const length = video.duration == null ? "" : ` (${formatTime(video.duration)})`;
      const option = new Option(`${saved.w ? "✓ " : ""}${video.number}. ${video.title}${length}`, String(index));
      option.title = videoTooltip(video);
      return option;
    }),
  );
  ui.videoSelect.disabled = false;
  ui.videoSelect.value = String(state.videoIndex);
  const video = currentVideo();
  ui.videoSelect.title = videoTooltip(video);

  const watched = progress.getVideoState(slug, video.number).w;
  ui.watchedToggle.disabled = false;
  ui.watchedToggle.setAttribute("aria-pressed", String(watched));
  ui.watchedToggle.title = watched ? "Watched. Click to mark as not watched" : "Mark as watched";
  ui.watchedToggle.setAttribute("aria-label", ui.watchedToggle.title);
}

/** Everything that shows watched marks: the video select, the day list and the progress line. */
function renderVideos() {
  renderVideoSelect();
  renderLessonList();
  renderLessonProgress();
}

/** Show or hide the day list; while hidden, the video fills the left panel. */
function setListHidden(hidden) {
  ui.videoPanel.classList.toggle("list-hidden", hidden);
  const label = hidden ? "Show the day list" : "Hide the day list";
  ui.listToggle.setAttribute("aria-expanded", String(!hidden));
  ui.listToggle.setAttribute("aria-label", label);
  ui.listToggle.title = `${label} (L)`;
  progress.saveListHidden(hidden);
  if (!hidden) ui.lessonList.querySelector(".current")?.scrollIntoView({ block: "nearest" });
}

const toggleList = () => setListHidden(!ui.videoPanel.classList.contains("list-hidden"));

/** Open the previous (-1) or next (+1) day in the list. */
function stepLesson(direction) {
  const index = state.lessons.findIndex((lesson) => lesson.slug === state.lesson?.slug);
  const next = index < 0 ? undefined : state.lessons[index + direction];
  if (next !== undefined) openLesson(next.slug);
}

function setWatched(number, watched) {
  progress.setWatched(state.lesson.slug, number, watched);
  player.setWatchedMark(number, watched);
  renderVideos();
}

/** Section sync on or off. Turning it on doesn't move the document; the next video opened does. */
function renderSyncToggle() {
  const video = currentVideo();
  ui.syncToggle.setAttribute("aria-pressed", String(state.sync));
  let title = state.sync
    ? "Section sync on: opening a video jumps the lesson to its section. Click to turn off (S)"
    : "Section sync off: the lesson stays where it is when a video opens. Click to turn on (S)";
  if (video !== null && video.section == null) title += "\nNo section is set for this video.";
  ui.syncToggle.title = title;
}

// ---------- Actions ----------

function toggleSync() {
  state.sync = !state.sync;
  progress.saveSync(state.sync);
  renderSyncToggle();
}

/** Section sync: show the current video's section, if it has one and sync is on. */
function syncDocument() {
  const section = currentVideo()?.section;
  if (state.sync && section != null) viewer.show(section);
}

/**
 * Open a video of the current lesson, paused (never auto-plays). `follow: false` keeps the document where it is,
 * for when the section is given explicitly (URL, resume).
 */
function openVideo(index, { follow = true } = {}) {
  const { lesson } = state;
  if (lesson === null || index < 0 || index >= lesson.videos.length) return;
  state.videoIndex = index;
  const video = lesson.videos[index];

  ui.videoEmpty.hidden = true;
  player.open(lesson.slug, video);
  ui.prevVideo.disabled = index === 0;
  ui.nextVideo.disabled = index === lesson.videos.length - 1;
  progress.saveLessonState(lesson.slug, { video: video.number });
  renderVideoSelect();
  renderSyncToggle();
  if (follow) syncDocument();
  updateHash();
}

/** Open a lesson at a section or an anchor (from a link), else where it was left. */
async function openLesson(slug, { video = null, section = null, anchor = "" } = {}) {
  const token = ++state.openToken;
  let lesson;
  try {
    lesson = await fetchLesson(slug);
  } catch (error) {
    console.error(error);
    ui.lessonProgress.textContent = "Could not load this day. Is the server running?";
    return;
  }
  if (token !== state.openToken) return;

  const saved = progress.getLessonState(slug);
  const wanted = video ?? saved.video;
  state.lesson = lesson;
  state.videoIndex = Math.max(0, lesson.videos.findIndex((item) => item.number === wanted));
  progress.saveLastLesson(slug);
  renderLessonList();
  setTabsLesson(slug);
  document.title = `${lesson.name} · ${APP_TITLE}`;

  // Always starts at a known place: a section from the URL, an anchor, the last position, or the top.
  const resume = section === null || section === saved.section;
  viewer.load(lesson.document, {
    section: section ?? saved.section ?? 1,
    offset: resume ? (saved.offset ?? 0) : 0,
    anchor,
  });
  side.load(lesson);
  ui.videoEmpty.hidden = true;
  if (lesson.videos.length) {
    openVideo(state.videoIndex, { follow: false });
  } else {
    player.close();
    ui.prevVideo.disabled = ui.nextVideo.disabled = true;
    renderVideoSelect();
    renderSyncToggle();
    updateHash();
  }
  renderLessonProgress();
}

/** When a video ends, open the next one in the lesson and play it; the last video of a lesson just stops. */
function playNext() {
  const { lesson } = state;
  if (lesson === null || state.videoIndex >= lesson.videos.length - 1) return;
  openVideo(state.videoIndex + 1);
  player.play();
}

// ---------- Start ----------

/** Show a message where the days would be listed. */
function showListMessage(text) {
  ui.lessonList.firstElementChild.textContent = text;
}

async function start() {
  initLayout($("workspace"), $("divider"));
  initVideoResize($("video-frame"), $("video-divider"), ui.lessonNav);
  setListHidden(progress.getListHidden());
  state.sync = progress.getSync();
  renderSyncToggle();

  ui.prevVideo.addEventListener("click", () => openVideo(state.videoIndex - 1));
  ui.nextVideo.addEventListener("click", () => openVideo(state.videoIndex + 1));
  ui.syncToggle.addEventListener("click", () => {
    ui.syncToggle.blur(); // hand the keyboard back to the shortcuts
    toggleSync();
  });
  $("help-button").addEventListener("click", () => ui.helpDialog.showModal());
  $("document-scroll").addEventListener("pointerup", () => $("document-scroll").focus({ preventScroll: true }));
  $("section-select").addEventListener("change", (event) => event.target.blur());
  ui.listToggle.addEventListener("click", () => {
    ui.listToggle.blur(); // hand the keyboard back to the shortcuts
    toggleList();
  });
  ui.videoSelect.addEventListener("change", () => {
    ui.videoSelect.blur(); // hand the keyboard back to the shortcuts
    openVideo(Number(ui.videoSelect.value));
  });
  ui.watchedToggle.addEventListener("click", () => {
    const video = currentVideo();
    if (video !== null) setWatched(video.number, !progress.getVideoState(state.lesson.slug, video.number).w);
  });

  initKeys({
    prevSection: () => viewer.prev(),
    nextSection: () => viewer.next(),
    prevVideo: () => openVideo(state.videoIndex - 1),
    nextVideo: () => openVideo(state.videoIndex + 1),
    scroll: (kind) => viewer.scroll(kind),
    nextTab: () => side.step(),
    toggleSync,
    showHelp: () => ui.helpDialog.showModal(),
    prevLesson: () => stepLesson(-1),
    nextLesson: () => stepLesson(1),
    toggleList,
  });

  // Back/forward or a hand-edited URL.
  window.addEventListener("hashchange", () => {
    const target = parseHash();
    if (target.slug === null) return;
    if (target.slug !== state.lesson?.slug) {
      openLesson(target.slug, target);
      return;
    }
    const index = state.lesson.videos.findIndex((video) => video.number === target.video);
    if (index >= 0 && index !== state.videoIndex) {
      openVideo(index, { follow: target.section === null });
    }
    if (target.section !== null && target.section !== viewer.section) viewer.show(target.section);
  });

  try {
    state.lessons = (await fetchLessons()).items;
  } catch (error) {
    console.error(error);
    showListMessage("Could not load days. Is the server running?");
    return;
  }
  if (!state.lessons.length) {
    showListMessage("No days found. Check the course folder and the settings.");
    return;
  }
  renderLessonList();

  const known = (slug) => state.lessons.some((lesson) => lesson.slug === slug);
  const fromHash = parseHash();
  if (known(fromHash.slug)) {
    await openLesson(fromHash.slug, fromHash);
  } else {
    const last = progress.getLastLesson();
    await openLesson(known(last) ? last : state.lessons[0].slug);
  }
}

start();
