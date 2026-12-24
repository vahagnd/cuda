"""Lesson response schemas."""

from pydantic import BaseModel


class LessonSummary(BaseModel):
    """Lesson as listed in the day list."""

    slug: str
    # The day's number; empty for a reference document.
    label: str
    title: str
    # Full name, e.g. "Day 3: Warp-Level Execution and Control Flow".
    name: str
    # Lessons with the same group are drawn together: "days" or "reference".
    group: str
    # Shown on hover: the document's path in the course folder.
    source_name: str | None = None
    video_count: int


class LessonListResponse(BaseModel):
    """All lessons in course order."""

    total: int
    items: list[LessonSummary]


class Video(BaseModel):
    """One video of a lesson."""

    number: int
    title: str
    youtube_id: str
    channel: str | None = None
    # False for a video from outside the main channels.
    main_channel: bool
    # Length in seconds, or None if not known.
    duration: float | None = None
    # Number of the document section the video belongs to, or None.
    section: int | None = None


class DocumentSection(BaseModel):
    """A section of a document: the title and introduction, then one per "##" heading."""

    number: int
    title: str


class Document(BaseModel):
    """A lesson's document as HTML, one ``<section data-section="n">`` per section."""

    sections: list[DocumentSection]
    html: str


class LessonFile(BaseModel):
    """A source file or an animation page of a lesson."""

    number: int
    # Path in the course folder, e.g. "day03/template.cu".
    name: str


class CodeFile(LessonFile):
    """A source file with its content."""

    text: str
    # The same text with syntax highlighting.
    html: str


class Lesson(BaseModel):
    """A lesson with its document, videos, code and animations."""

    slug: str
    label: str
    title: str
    name: str
    group: str
    source_name: str | None = None
    videos: list[Video]
    code_files: list[LessonFile]
    animations: list[LessonFile]
    # None if the document can't be read.
    document: Document | None = None
