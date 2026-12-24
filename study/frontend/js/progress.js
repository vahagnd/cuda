// Study progress kept in localStorage. Keys:
//   cuda.videos   {"<slug>/<n>": {t: seconds, d: duration, w: watched}}
//   cuda.lessons  {"<slug>": {video: n, section: s, offset: px}}   last video and reading position per day
//   cuda.last     "<slug>"                          last opened day
//   cuda.split    number                            left panel width, percent
//   cuda.videoHeight number | null                  video height in dvh (null: 16:9 from the width)
//   cuda.speed    number                            playback speed
//   cuda.sync     boolean                           section sync on (opening a video jumps the lesson to its section)
//   cuda.sideTab  "video" | "code" | "animations"  last chosen tab of the left panel
//   cuda.listHidden boolean                         day list hidden (the video fills the left panel)
//   cuda.tabOrder ["<tab id>", ...]                 the top-bar tabs in the order the student dragged them into
//   cuda.exam     {"<slug>/<n>": {c, a, s, ok}}     mock exam answers: chosen option, written text, model answer
//                                                   shown, ok = correct (choice) or self-marked "Got it" (written)
//   cuda.examLast "<slug>"                          last opened mock exam chapter
//   cuda.prerequisites ["<topic key>", ...]         prerequisite topics marked "I know this"
//   cuda.prerequisitesLast "<topic key>"            last opened prerequisite topic

const PREFIX = "cuda";
const KEY_VIDEOS = `${PREFIX}.videos`;
const KEY_LESSONS = `${PREFIX}.lessons`;
const KEY_LAST = `${PREFIX}.last`;
const KEY_SPLIT = `${PREFIX}.split`;
const KEY_VIDEO_HEIGHT = `${PREFIX}.videoHeight`;
const KEY_SPEED = `${PREFIX}.speed`;
const KEY_SYNC = `${PREFIX}.sync`;
const KEY_SIDE_TAB = `${PREFIX}.sideTab`;
const KEY_LIST_HIDDEN = `${PREFIX}.listHidden`;
const KEY_TAB_ORDER = `${PREFIX}.tabOrder`;
const KEY_EXAM = `${PREFIX}.exam`;
const KEY_EXAM_LAST = `${PREFIX}.examLast`;
const KEY_PREREQUISITES = `${PREFIX}.prerequisites`;
const KEY_PREREQUISITES_LAST = `${PREFIX}.prerequisitesLast`;

/** Share of a video that counts as watched. */
export const WATCHED_RATIO = 0.9;

function load(key, fallback) {
  try {
    const raw = localStorage.getItem(key);
    return raw === null ? fallback : JSON.parse(raw);
  } catch {
    return fallback;
  }
}

function store(key, value) {
  try {
    localStorage.setItem(key, JSON.stringify(value));
  } catch {
    // Storage full or disabled: progress is a convenience, the app keeps working without it.
  }
}

// ---------- Videos ----------

const videoKey = (slug, number) => `${slug}/${number}`;

export function getVideoState(slug, number) {
  return load(KEY_VIDEOS, {})[videoKey(slug, number)] ?? { t: 0, d: 0, w: false };
}

function updateVideoState(slug, number, change) {
  const videos = load(KEY_VIDEOS, {});
  const key = videoKey(slug, number);
  videos[key] = { ...(videos[key] ?? { t: 0, d: 0, w: false }), ...change };
  store(KEY_VIDEOS, videos);
}

export function savePosition(slug, number, seconds, duration) {
  updateVideoState(slug, number, { t: Math.round(seconds * 10) / 10, d: Math.round(duration * 10) / 10 || 0 });
}

export function markWatched(slug, number) {
  updateVideoState(slug, number, { w: true });
}

/** Set or clear a video's watched mark by hand. Clearing it also forgets the position, so it starts over. */
export function setWatched(slug, number, watched) {
  updateVideoState(slug, number, watched ? { w: true } : { w: false, t: 0 });
}

export function countWatched(slug, numbers) {
  const videos = load(KEY_VIDEOS, {});
  return numbers.filter((number) => videos[videoKey(slug, number)]?.w).length;
}

// ---------- Lessons ----------

export function getLessonState(slug) {
  return load(KEY_LESSONS, {})[slug] ?? {};
}

export function saveLessonState(slug, change) {
  const lessons = load(KEY_LESSONS, {});
  lessons[slug] = { ...(lessons[slug] ?? {}), ...change };
  store(KEY_LESSONS, lessons);
}

export const getLastLesson = () => load(KEY_LAST, null);
export const saveLastLesson = (slug) => store(KEY_LAST, slug);

// ---------- Layout and player preferences ----------

export const getSplit = () => load(KEY_SPLIT, null);
export const saveSplit = (percent) => store(KEY_SPLIT, percent);

export const getVideoHeight = () => load(KEY_VIDEO_HEIGHT, null);
export const saveVideoHeight = (dvh) => store(KEY_VIDEO_HEIGHT, dvh);

export const getSpeed = () => load(KEY_SPEED, 1);
export const saveSpeed = (rate) => store(KEY_SPEED, rate);

export const getSync = () => load(KEY_SYNC, true);
export const saveSync = (on) => store(KEY_SYNC, on);

export const getSideTab = () => load(KEY_SIDE_TAB, null);
export const saveSideTab = (tab) => store(KEY_SIDE_TAB, tab);

export const getListHidden = () => load(KEY_LIST_HIDDEN, false);
export const saveListHidden = (hidden) => store(KEY_LIST_HIDDEN, hidden);

/** The top-bar tabs' order as tab ids, e.g. ["exam-tab", "lessons-tab"], or null (as in the HTML). */
export const getTabOrder = () => load(KEY_TAB_ORDER, null);
export const saveTabOrder = (ids) => store(KEY_TAB_ORDER, ids);

// ---------- Mock exam ----------

const questionKey = (slug, number) => `${slug}/${number}`;

export function getAnswer(slug, number) {
  return load(KEY_EXAM, {})[questionKey(slug, number)] ?? {};
}

/** Merge a change into a question's answer; a key set to undefined is removed. */
export function updateAnswer(slug, number, change) {
  const answers = load(KEY_EXAM, {});
  const key = questionKey(slug, number);
  const next = { ...(answers[key] ?? {}), ...change };
  for (const name of Object.keys(next)) if (next[name] === undefined) delete next[name];
  if (Object.keys(next).length) answers[key] = next;
  else delete answers[key];
  store(KEY_EXAM, answers);
}

/** Forget every answer of a chapter. */
export function clearAnswers(slug) {
  const answers = load(KEY_EXAM, {});
  for (const key of Object.keys(answers)) if (key.startsWith(`${slug}/`)) delete answers[key];
  store(KEY_EXAM, answers);
}

/** Questions 1..count of a chapter: how many are answered (graded or self-marked) and how many are correct. */
export function countAnswers(slug, count) {
  const answers = load(KEY_EXAM, {});
  let answered = 0;
  let correct = 0;
  for (let number = 1; number <= count; number++) {
    const ok = answers[questionKey(slug, number)]?.ok;
    if (ok === undefined) continue;
    answered++;
    if (ok) correct++;
  }
  return { answered, correct };
}

export const getLastChapter = () => load(KEY_EXAM_LAST, null);
export const saveLastChapter = (slug) => store(KEY_EXAM_LAST, slug);

// ---------- Prerequisites ----------

export const isTopicKnown = (key) => load(KEY_PREREQUISITES, []).includes(key);

export function setTopicKnown(key, known) {
  const others = load(KEY_PREREQUISITES, []).filter((other) => other !== key);
  store(KEY_PREREQUISITES, known ? [...others, key] : others);
}

export const getLastTopic = () => load(KEY_PREREQUISITES_LAST, null);
export const saveLastTopic = (key) => store(KEY_PREREQUISITES_LAST, key);
