"""Prerequisites: what to know before the course, read from the prerequisites file."""

import logging
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, ValidationError
from settings import study_settings
from utils.data_files import read_json

from services.catalog import CourseCatalog, get_course_catalog
from services.entries import LessonEntry

logger = logging.getLogger(__name__)


class CheckEntry(BaseModel):
    """One self-check question with its answer."""

    question: str = Field(min_length=1)
    answer: str = Field(min_length=1)


class TopicEntry(BaseModel):
    """One topic as written in the prerequisites file."""

    key: str = Field(pattern=r"^[a-z0-9-]+$")
    title: str = Field(min_length=1)
    level: Literal["must", "helpful"]
    text: str = Field(min_length=1)
    # Slugs of the lessons that use the topic.
    lessons: list[str] = []
    checks: list[CheckEntry] = []


class PrerequisiteBank:
    """Read-only list of topics, in the file's order, built once from the prerequisites file."""

    def __init__(self, catalog: CourseCatalog, prerequisites_file: Path | None) -> None:
        """Initialize the PrerequisiteBank from the prerequisites file.

        Parameters
        ----------
        catalog : CourseCatalog
            Course catalog, to look up the lessons the topics name.
        prerequisites_file : Path | None
            JSON list of topics, see ``TopicEntry``. A broken topic is skipped with a warning.
        """
        lessons = {lesson.slug: lesson for lesson in catalog.get_all()}
        self.topics: list[tuple[TopicEntry, list[LessonEntry]]] = []
        seen: set[str] = set()
        for item in read_json(prerequisites_file, "prerequisites", list):
            try:
                topic = TopicEntry.model_validate(item)
            except ValidationError:
                logger.warning("Read prerequisites skipped an entry: entry=%r", item, exc_info=True)
                continue
            if topic.key in seen:
                logger.warning("Read prerequisites skipped an entry: duplicate key=%s", topic.key)
                continue
            seen.add(topic.key)
            unknown = [slug for slug in topic.lessons if slug not in lessons]
            if unknown:
                logger.warning("Prerequisite names lessons that aren't shown: key=%s slugs=%s", topic.key, unknown)
            self.topics.append((topic, [lessons[slug] for slug in topic.lessons if slug in lessons]))
        logger.info("Prerequisites built: topics=%s", len(self.topics))

    def get_all(self) -> list[tuple[TopicEntry, list[LessonEntry]]]:
        """Get every topic with the lessons that use it.

        Returns
        -------
        list[tuple[TopicEntry, list[LessonEntry]]]
            The topics in the file's order.
        """
        return self.topics


@lru_cache(maxsize=1)
def get_prerequisite_bank() -> PrerequisiteBank:
    """Build the prerequisites once and reuse them.

    Returns
    -------
    PrerequisiteBank
        Topics of ``study_settings.prerequisites_file`` for the shared course catalog.
    """
    return PrerequisiteBank(get_course_catalog(), study_settings.prerequisites_file)
