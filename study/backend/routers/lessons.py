"""Lesson routes."""

import logging
from pathlib import Path

from dependencies.services import CatalogDependency, DocumentStoreDependency
from fastapi import APIRouter, HTTPException, status
from models.lesson import (
    CodeFile,
    Document,
    DocumentSection,
    Lesson,
    LessonFile,
    LessonListResponse,
    LessonSummary,
    Video,
)
from services.highlight import highlight_code

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/lessons", tags=["lessons"])


@router.get("", status_code=status.HTTP_200_OK)
async def list_lessons(catalog: CatalogDependency) -> LessonListResponse:
    """List all lessons in course order.

    Parameters
    ----------
    catalog : CourseCatalog
        Course catalog.

    Returns
    -------
    LessonListResponse
        Every lesson with its video count.
    """
    items = [
        LessonSummary(
            slug=lesson.slug,
            label=lesson.label,
            title=lesson.title,
            name=lesson.name,
            group=lesson.group,
            source_name=lesson.source_name,
            video_count=len(lesson.videos),
        )
        for lesson in catalog.get_all()
    ]
    logger.info("List lessons: total=%s", len(items))
    return LessonListResponse(total=len(items), items=items)


# Not async: reading and rendering a document would block the event loop, so FastAPI runs these in a thread.
@router.get(
    "/{lesson_slug}",
    status_code=status.HTTP_200_OK,
    responses={404: {"description": "Lesson not found"}},
)
def get_lesson(catalog: CatalogDependency, documents: DocumentStoreDependency, lesson_slug: str) -> Lesson:
    """Get one lesson: its document, its videos and the names of its code files and animations.

    Parameters
    ----------
    catalog : CourseCatalog
        Course catalog.
    documents : DocumentStore
        The lessons' documents.
    lesson_slug : str
        Lesson slug.

    Returns
    -------
    Lesson
        The lesson.

    Raises
    ------
    HTTPException
        404 if no lesson has this slug.
    """
    lesson = catalog.get_one_or_none(lesson_slug)
    if lesson is None:
        logger.warning("Get lesson failed: not found: slug=%r", lesson_slug)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lesson not found")

    document = documents.get_one_or_none(lesson)
    logger.info("Got lesson: slug=%s videos=%s", lesson.slug, len(lesson.videos))
    return Lesson(
        slug=lesson.slug,
        label=lesson.label,
        title=lesson.title,
        name=lesson.name,
        group=lesson.group,
        source_name=lesson.source_name,
        videos=[
            Video(
                number=video.number,
                title=video.title,
                youtube_id=video.youtube_id,
                channel=video.channel,
                main_channel=catalog.is_main_channel(video),
                duration=round(video.duration, 1) if video.duration is not None else None,
                section=document.find_section_or_none(video.section) if document is not None else None,
            )
            for video in lesson.videos
        ],
        code_files=_list_files(lesson.code_paths, documents.course_dir),
        animations=_list_files(lesson.animation_paths, documents.course_dir),
        document=Document(
            sections=[DocumentSection(number=number, title=title) for number, title in enumerate(document.sections, 1)],
            html=document.html,
        )
        if document is not None
        else None,
    )


@router.get(
    "/{lesson_slug}/code/{number}",
    status_code=status.HTTP_200_OK,
    responses={404: {"description": "Code file not found"}},
)
def get_code_file(
    catalog: CatalogDependency,
    documents: DocumentStoreDependency,
    lesson_slug: str,
    number: int,
) -> CodeFile:
    """Get one of a lesson's source files, plain and highlighted.

    Parameters
    ----------
    catalog : CourseCatalog
        Course catalog.
    documents : DocumentStore
        The lessons' documents, for the course folder.
    lesson_slug : str
        Lesson slug.
    number : int
        1-based number in the lesson's ``code_files``.

    Returns
    -------
    CodeFile
        The file's text and its highlighted HTML.

    Raises
    ------
    HTTPException
        404 if the lesson or the file doesn't exist.
    """
    lesson = catalog.get_one_or_none(lesson_slug)
    path = lesson.code_paths[number - 1] if lesson is not None and 1 <= number <= len(lesson.code_paths) else None
    if path is None or not path.is_file():
        logger.warning("Get code file failed: not found: slug=%r number=%s", lesson_slug, number)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Code file not found")

    text = path.read_text(encoding="utf-8", errors="replace")
    logger.info("Got code file: slug=%s number=%s", lesson_slug, number)
    return CodeFile(
        number=number,
        name=path.relative_to(documents.course_dir).as_posix(),
        text=text,
        html=highlight_code(text, path.suffix.removeprefix(".")),
    )


def _list_files(paths: list[Path], course_dir: Path) -> list[LessonFile]:
    return [
        LessonFile(number=number, name=path.relative_to(course_dir).as_posix()) for number, path in enumerate(paths, 1)
    ]
