"""Course catalog: the course's lessons in order, each with its document and videos."""

import logging
from functools import lru_cache

from settings import study_settings

from services.course import load_lessons
from services.entries import LessonEntry, VideoEntry

logger = logging.getLogger(__name__)


class CourseCatalog:
    """Read-only index of the course's lessons, built once per process."""

    def __init__(self, lessons: list[LessonEntry], main_channels: tuple[str, ...] = ()) -> None:
        """Initialize the CourseCatalog.

        Parameters
        ----------
        lessons : list[LessonEntry]
            Every lesson in course order. A lesson whose slug repeats an earlier one is skipped with a warning.
        main_channels : tuple[str, ...]
            Names of the main video channels; a video from any other channel is marked as such. With none, every
            video counts as a main-channel one.
        """
        self.main_channels = frozenset(main_channels)
        self.lessons: list[LessonEntry] = []
        self._by_slug: dict[str, LessonEntry] = {}
        for lesson in lessons:
            if lesson.slug in self._by_slug:
                logger.warning("Catalog skipped a duplicate slug: key=%s slug=%s", lesson.key, lesson.slug)
                continue
            self.lessons.append(lesson)
            self._by_slug[lesson.slug] = lesson
        logger.info(
            "Course catalog built: lessons=%s videos=%s",
            len(self.lessons),
            sum(len(lesson.videos) for lesson in self.lessons),
        )

    def get_all(self) -> list[LessonEntry]:
        """Get every lesson in course order.

        Returns
        -------
        list[LessonEntry]
            All lessons.
        """
        return self.lessons

    def get_one_or_none(self, slug: str) -> LessonEntry | None:
        """Get a lesson by its slug.

        Parameters
        ----------
        slug : str
            Lesson slug.

        Returns
        -------
        LessonEntry | None
            The lesson, or None if no lesson has this slug.
        """
        return self._by_slug.get(slug)

    @staticmethod
    def get_video_or_none(lesson: LessonEntry, number: int) -> VideoEntry | None:
        """Get a lesson's video by its number.

        Parameters
        ----------
        lesson : LessonEntry
            The lesson to look in.
        number : int
            Video number.

        Returns
        -------
        VideoEntry | None
            The video, or None if the lesson has no video with this number.
        """
        return next((video for video in lesson.videos if video.number == number), None)

    def is_main_channel(self, video: VideoEntry) -> bool:
        """Tell whether a video comes from one of the main channels.

        Parameters
        ----------
        video : VideoEntry
            The video.

        Returns
        -------
        bool
            True if its channel is one of the main channels, or if no main channels are set.
        """
        return not self.main_channels or video.channel in self.main_channels


@lru_cache(maxsize=1)
def get_course_catalog() -> CourseCatalog:
    """Build the course catalog once and reuse it.

    Returns
    -------
    CourseCatalog
        The lessons that ``services/course.py`` finds with ``study_settings``.
    """
    return CourseCatalog(load_lessons(study_settings), study_settings.main_channels)
