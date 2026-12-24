"""The course's lessons: the 15 days, then the reference documents.

This is the course-specific part of the catalog: ``load_lessons`` returns every lesson in course order. The rest of
the app only uses the ``LessonEntry`` fields (see ``services/entries.py``). The rules are written down in AGENTS.md.
"""

import logging
import re
from pathlib import Path

from settings import StudySettings
from utils.links import find_links, resolve_link

from services.entries import LessonEntry, VideoEntry
from services.youtube import read_videos

logger = logging.getLogger(__name__)

CODE_SUFFIXES = (".cu", ".h")
ANIMATION_SUFFIX = ".html"

# The course's documents that belong to no single day, in the order they are listed: (slug, file name, title).
REFERENCES = (
    ("overview", "README.md", "Course Overview"),
    ("glossary", "GLOSSARY.md", "Glossary"),
    ("api", "API.md", "API Index"),
    ("intrinsics", "INTRINSICS.md", "Intrinsics Cheat Sheet"),
    ("architecture", "ARCHITECTURE.md", "Architecture Deep Dive"),
    ("performance", "PERFORMANCE.md", "Performance Checklist"),
    ("tasks", "TASKS.md", "100 Practice Tasks"),
    ("midterm", "MIDTERM.md", "Midterm"),
    ("final", "FINAL.md", "Final Exam"),
)

_DAY_FOLDER = re.compile(r"day(?P<number>\d+)")
_DAY_HEADING = re.compile(r"^#\s+Day\s+\d+\s*[:.–—-]\s*(?P<title>.+?)\s*$", re.MULTILINE)  # noqa: RUF001


def load_lessons(settings: StudySettings) -> list[LessonEntry]:
    """Find the course's lessons, in order.

    Parameters
    ----------
    settings : StudySettings
        App settings.

    Returns
    -------
    list[LessonEntry]
        The days by number, then the reference documents that exist; empty if the course folder is missing.
    """
    course_dir = settings.course_dir.resolve()
    if not course_dir.is_dir():
        logger.warning("Scan course found no folder: dir=%s", course_dir)
        return []
    videos = read_videos(settings.videos_file)
    lessons = []
    for number, folder in _find_days(course_dir):
        lesson = _load_day(course_dir, folder, number, videos.get(folder.name, []))
        if lesson is not None:
            lessons.append(lesson)
    for slug, file_name, title in REFERENCES:
        path = course_dir / file_name
        text = _read_text_or_none(path)
        if text is None:
            continue
        lessons.append(
            LessonEntry(
                key=slug,
                slug=slug,
                label="",
                title=title,
                name=title,
                group="reference",
                document_path=path,
                videos=videos.get(slug, []),
                animation_paths=_linked_files(text, path, course_dir, (ANIMATION_SUFFIX,)),
                code_paths=_linked_files(text, path, course_dir, CODE_SUFFIXES),
                source_name=file_name,
            ),
        )
    unknown = sorted(set(videos) - {lesson.key for lesson in lessons})
    if unknown:
        logger.warning("Videos name lessons that don't exist: keys=%s", unknown)
    return lessons


def _find_days(course_dir: Path) -> list[tuple[int, Path]]:
    days = []
    for folder in course_dir.iterdir():
        match = _DAY_FOLDER.fullmatch(folder.name)
        if match is not None and folder.is_dir():
            days.append((int(match["number"]), folder))
    return sorted(days)


def _load_day(course_dir: Path, folder: Path, number: int, videos: list[VideoEntry]) -> LessonEntry | None:
    path = folder / "README.md"
    text = _read_text_or_none(path)
    if text is None:
        return None
    heading = _DAY_HEADING.search(text)
    title = heading["title"] if heading is not None else f"Day {number}"
    # The day's own files first (its template, its animation pages), then the ones its text links to.
    own_code = sorted(file for file in folder.iterdir() if file.suffix in CODE_SUFFIXES)
    own_animations = sorted(file for file in folder.iterdir() if file.suffix == ANIMATION_SUFFIX)
    return LessonEntry(
        key=folder.name,
        slug=folder.name,
        label=str(number),
        title=title,
        name=f"Day {number}: {title}" if heading is not None else title,
        group="days",
        document_path=path,
        videos=videos,
        code_paths=_unique(own_code + _linked_files(text, path, course_dir, CODE_SUFFIXES)),
        animation_paths=_unique(own_animations + _linked_files(text, path, course_dir, (ANIMATION_SUFFIX,))),
        source_name=f"{folder.name}/README.md",
    )


def _read_text_or_none(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        logger.warning("Skipped a lesson, its document can't be read: path=%s error=%s", path, error)
        return None


def _linked_files(text: str, document_path: Path, course_dir: Path, suffixes: tuple[str, ...]) -> list[Path]:
    targets = (resolve_link(link, document_path, course_dir) for link in find_links(text))
    return _unique([path for path, _ in targets if path is not None and path.suffix in suffixes and path.is_file()])


def _unique(paths: list[Path]) -> list[Path]:
    return list(dict.fromkeys(paths))
