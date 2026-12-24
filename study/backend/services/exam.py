"""Mock exam: practice questions per lesson, read from the exam questions file."""

import json
import logging
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Literal

from settings import study_settings

from services.catalog import CourseCatalog, get_course_catalog
from services.entries import LessonEntry

logger = logging.getLogger(__name__)

# A multiple-choice question has between this many options.
_MIN_OPTIONS, _MAX_OPTIONS = 2, 6


@dataclass(frozen=True)
class ExamQuestion:
    """One practice question of a lesson."""

    number: int
    # "choice": graded by the page; "open": the student reveals the model answer and marks themselves.
    kind: Literal["choice", "open"]
    text: str
    # The correct option's 0-based index for a choice question, the model answer for an open one.
    answer: int | str
    options: tuple[str, ...] = ()
    explanation: str | None = None
    # Heading of the document section the question is about, or None.
    section: str | None = None


@dataclass(frozen=True)
class ExamChapter:
    """A lesson with its practice questions."""

    lesson: LessonEntry
    questions: list[ExamQuestion]


class ExamBank:
    """Read-only question bank, in course order, built once from the questions file."""

    def __init__(self, catalog: CourseCatalog, questions_file: Path | None) -> None:
        """Initialize the ExamBank from the questions file.

        Parameters
        ----------
        catalog : CourseCatalog
            Course catalog; only its lessons get chapters, in its order.
        questions_file : Path | None
            JSON object mapping lesson keys to lists of questions, see ``_parse_question``.
        """
        questions = _read_questions(questions_file)
        self.chapters = [
            ExamChapter(lesson=lesson, questions=questions[lesson.key])
            for lesson in catalog.get_all()
            if questions.get(lesson.key)
        ]
        self._by_slug = {chapter.lesson.slug: chapter for chapter in self.chapters}
        unknown = sorted(set(questions) - {chapter.lesson.key for chapter in self.chapters})
        if unknown:
            logger.warning("Exam questions name lessons that aren't shown: keys=%s", unknown)
        logger.info(
            "Exam bank built: chapters=%s questions=%s",
            len(self.chapters),
            sum(len(chapter.questions) for chapter in self.chapters),
        )

    def get_all(self) -> list[ExamChapter]:
        """Get every chapter in course order.

        Returns
        -------
        list[ExamChapter]
            The lessons that have questions, in course order.
        """
        return self.chapters

    def get_one_or_none(self, slug: str) -> ExamChapter | None:
        """Get a chapter by its lesson's slug.

        Parameters
        ----------
        slug : str
            Lesson slug.

        Returns
        -------
        ExamChapter | None
            The chapter, or None if no lesson with this slug has questions.
        """
        return self._by_slug.get(slug)


def _read_questions(questions_file: Path | None) -> dict[str, list[ExamQuestion]]:
    # {"<lesson key>": [question, ...]}. A broken question is skipped with a warning; the rest still load.
    if questions_file is None or not questions_file.is_file():
        logger.warning("Read exam questions found no file: file=%s", questions_file)
        return {}
    try:
        data = json.loads(questions_file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        logger.warning("Read exam questions failed: file=%s", questions_file, exc_info=True)
        return {}
    if not isinstance(data, dict):
        logger.warning("Read exam questions failed: not a JSON object: file=%s", questions_file)
        return {}

    questions: dict[str, list[ExamQuestion]] = {}
    for key, items in data.items():
        if not isinstance(items, list):
            logger.warning("Read exam questions skipped a lesson: not a list: key=%s", key)
            continue
        entries: list[ExamQuestion] = []
        for item in items:
            entry = _parse_question(item, number=len(entries) + 1)
            if entry is None:
                logger.warning("Read exam questions skipped an entry: key=%s entry=%r", key, item)
                continue
            entries.append(entry)
        questions[str(key)] = entries
    return questions


def _text_or_none(value: object) -> str | None:
    return value.strip() or None if isinstance(value, str) else None


def _parse_question(item: object, number: int) -> ExamQuestion | None:
    # {"type": "choice", "question": str, "options": [str, ...], "answer": index, "explanation"?: str,
    #  "section"?: heading}
    # {"type": "open", "question": str, "answer": str, "section"?: heading}
    if not isinstance(item, dict):
        return None
    text = _text_or_none(item.get("question"))
    if text is None:
        return None
    section = _text_or_none(item.get("section"))
    if item.get("type") == "open":
        model_answer = _text_or_none(item.get("answer"))
        return (
            ExamQuestion(number=number, kind="open", text=text, answer=model_answer, section=section)
            if model_answer is not None
            else None
        )
    if item.get("type") != "choice":
        return None
    options, answer = _parse_choice(item.get("options"), item.get("answer"))
    if answer is None:
        return None
    return ExamQuestion(
        number=number,
        kind="choice",
        text=text,
        answer=answer,
        options=options,
        explanation=_text_or_none(item.get("explanation")),
        section=section,
    )


def _parse_choice(options: object, answer: object) -> tuple[tuple[str, ...], int | None]:
    # The options and the correct option's index; the index is None if either is broken.
    if not isinstance(options, list) or not _MIN_OPTIONS <= len(options) <= _MAX_OPTIONS:
        return (), None
    cleaned = tuple(text for option in options if (text := _text_or_none(option)) is not None)
    if len(cleaned) != len(options) or isinstance(answer, bool) or not isinstance(answer, int):
        return (), None
    return cleaned, answer if 0 <= answer < len(cleaned) else None


@lru_cache(maxsize=1)
def get_exam_bank() -> ExamBank:
    """Build the exam question bank once and reuse it.

    Returns
    -------
    ExamBank
        Questions of ``study_settings.exam_file`` for the shared course catalog.
    """
    return ExamBank(get_course_catalog(), study_settings.exam_file)
