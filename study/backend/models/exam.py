"""Mock exam response schemas."""

from typing import Literal

from pydantic import BaseModel


class ExamQuestion(BaseModel):
    """One practice question."""

    number: int
    # "choice": graded by the page; "open": the student reveals the model answer and marks themselves.
    type: Literal["choice", "open"]
    question: str
    # Choice questions only.
    options: list[str] = []
    # The correct option's 0-based index for a choice question, the model answer for an open one.
    answer: int | str
    # Choice questions only: why the answer is right.
    explanation: str | None = None
    # The document section the question is about: its number and title, or None.
    section: int | None = None
    section_title: str | None = None


class ExamChapterSummary(BaseModel):
    """A lesson as listed in the exam's chapter list."""

    slug: str
    label: str
    title: str
    name: str
    group: str
    source_name: str | None = None
    question_count: int
    choice_count: int


class ExamOverview(BaseModel):
    """Every chapter of the mock exam, in course order."""

    total: int
    question_total: int
    items: list[ExamChapterSummary]


class ExamChapter(BaseModel):
    """A lesson's practice questions."""

    slug: str
    label: str
    title: str
    name: str
    group: str
    source_name: str | None = None
    questions: list[ExamQuestion]
