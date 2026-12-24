"""What a lesson is: the records the course file builds and the catalog serves."""

from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class VideoEntry:
    """One video of a lesson."""

    # Numbered from 1 within the lesson; the URL and the saved progress use it.
    number: int
    title: str
    # The YouTube video id (11 characters).
    youtube_id: str
    # Seconds; None if not known.
    duration: float | None = None
    # Heading of the document section the video belongs to; None if not given.
    section: str | None = None
    # The YouTube channel, shown on hover; None if not given.
    channel: str | None = None


@dataclass(frozen=True)
class LessonEntry:
    """One lesson (a course day or a reference document), and where its files are. The files are only read."""

    # The lesson's name in the app's data files (videos, questions). Here always the same as the slug.
    key: str
    # The lesson's id in URLs and saved progress: lower case, no "/", stable across restarts.
    slug: str
    # Short number shown before the title in lists, e.g. "3"; empty for none.
    label: str
    # The title shown after the label in lists, e.g. "Warp-Level Execution and Control Flow".
    title: str
    # Full name for headings, hover text and the window title, e.g. "Day 3: Warp-Level Execution and Control Flow".
    name: str
    # Lessons with the same group are drawn together in the lesson list (a thin line starts a new group).
    group: str
    # The Markdown document shown on the right.
    document_path: Path
    videos: list[VideoEntry] = field(default_factory=list)
    # Source files (.cu, .h) shown in the Code tab, the day's template first.
    code_paths: list[Path] = field(default_factory=list)
    # Interactive HTML pages shown in the Animations tab.
    animation_paths: list[Path] = field(default_factory=list)
    # Shown on hover in the lesson list; None for nothing.
    source_name: str | None = None
