"""Prerequisites response schemas."""

from typing import Literal

from pydantic import BaseModel


class PrerequisiteCheck(BaseModel):
    """One self-check question with its answer."""

    question: str
    answer: str


class PrerequisiteLesson(BaseModel):
    """A lesson that uses a topic."""

    slug: str
    label: str
    name: str


class PrerequisiteTopic(BaseModel):
    """One thing to know before the course."""

    # Stable id: the page's URL hash and the student's "known" marks use it.
    key: str
    title: str
    # "must": needed from the first days; "helpful": can be learned along the way.
    level: Literal["must", "helpful"]
    text: str
    lessons: list[PrerequisiteLesson]
    checks: list[PrerequisiteCheck]


class PrerequisiteList(BaseModel):
    """Every topic, in the file's order."""

    total: int
    items: list[PrerequisiteTopic]
