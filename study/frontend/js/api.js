// Backend API and media URLs.

async function getJson(url) {
  const response = await fetch(url);
  if (!response.ok) {
    throw new Error(`${url}: ${response.status} ${response.statusText}`);
  }
  return response.json();
}

/** All days in course order: {total, items: [{slug, label, title, name, group, source_name, video_count}]}. */
export function fetchLessons() {
  return getJson("/api/lessons");
}

/** One day: {slug, label, title, name, group, source_name, videos: [{number, title, duration, section, ...}], code_files: [{number, name}], animations: [{number, name}], document: {sections, html} | null}. */
export function fetchLesson(slug) {
  return getJson(`/api/lessons/${encodeURIComponent(slug)}`);
}

/** Mock exam chapters: {total, question_total, items: [{slug, label, title, name, group, source_name, question_count, choice_count}]}. */
export function fetchExam() {
  return getJson("/api/exam");
}

/** One chapter's questions: {slug, label, title, name, group, source_name, questions: [{number, type, question, options, answer, explanation, section, section_title}]}. */
export function fetchExamChapter(slug) {
  return getJson(`/api/exam/${encodeURIComponent(slug)}`);
}

/** What to know before the course: {total, items: [{key, title, level, text, lessons: [{slug, label, name}], checks: [{question, answer}]}]}. */
export function fetchPrerequisites() {
  return getJson("/api/prerequisites");
}

/** One of a day's source files: {number, name, text, html}. */
export function fetchCode(slug, number) {
  return getJson(`/api/lessons/${encodeURIComponent(slug)}/code/${number}`);
}

export function animationUrl(slug, number) {
  return `/media/lessons/${encodeURIComponent(slug)}/animations/${number}`;
}
