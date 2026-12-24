"""Media routes: the documents' images and the interactive animation pages."""

import logging

from dependencies.services import CatalogDependency, DocumentStoreDependency
from fastapi import APIRouter, HTTPException, status
from fastapi.responses import FileResponse, HTMLResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/media/lessons", tags=["media"])

# The browser asks again each time (cheap, ETag-based), so an updated file shows at once.
_CACHE_CONTROL = "no-cache"
# An animation page runs its own scripts, but cut off from the app: its storage, its page and its API.
_ANIMATION_POLICY = "sandbox allow-scripts"
# The pages' "back to Day N" links lead to the README next to the file: nowhere here, and its lesson is already open.
_HIDE_DOCUMENT_LINKS = '\n<style>a[href$=".md"] { display: none; }</style>\n'


@router.get(
    "/{lesson_slug}/images/{name:path}",
    status_code=status.HTTP_200_OK,
    response_class=FileResponse,
    responses={404: {"description": "Image not found"}},
)
def get_image(
    catalog: CatalogDependency,
    documents: DocumentStoreDependency,
    lesson_slug: str,
    name: str,
) -> FileResponse:
    """Get an image that a lesson's document shows.

    Parameters
    ----------
    catalog : CourseCatalog
        Course catalog.
    documents : DocumentStore
        The lessons' documents.
    lesson_slug : str
        Lesson slug.
    name : str
        The image's path in the course folder. It is looked up among the document's images, never opened as a path.

    Returns
    -------
    FileResponse
        The image.

    Raises
    ------
    HTTPException
        404 if the lesson's document doesn't show this image.
    """
    lesson = catalog.get_one_or_none(lesson_slug)
    document = documents.get_one_or_none(lesson) if lesson is not None else None
    path = document.images.get(name) if document is not None else None
    if path is None or not path.is_file():
        logger.warning("Get image failed: not found: slug=%r name=%r", lesson_slug, name)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Image not found")
    return FileResponse(path, headers={"Cache-Control": _CACHE_CONTROL})


@router.get(
    "/{lesson_slug}/animations/{number}",
    status_code=status.HTTP_200_OK,
    response_class=HTMLResponse,
    responses={404: {"description": "Animation not found"}},
)
def get_animation(catalog: CatalogDependency, lesson_slug: str, number: int) -> HTMLResponse:
    """Get one of a lesson's interactive animation pages.

    Parameters
    ----------
    catalog : CourseCatalog
        Course catalog.
    lesson_slug : str
        Lesson slug.
    number : int
        1-based number in the lesson's ``animations``.

    Returns
    -------
    HTMLResponse
        The page, ``text/html``, sandboxed.

    Raises
    ------
    HTTPException
        404 if the lesson or the page doesn't exist.
    """
    lesson = catalog.get_one_or_none(lesson_slug)
    paths = lesson.animation_paths if lesson is not None else []
    if not 1 <= number <= len(paths) or not paths[number - 1].is_file():
        logger.warning("Get animation failed: not found: slug=%r number=%s", lesson_slug, number)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Animation not found")
    return HTMLResponse(
        paths[number - 1].read_text(encoding="utf-8") + _HIDE_DOCUMENT_LINKS,
        headers={"Cache-Control": _CACHE_CONTROL, "Content-Security-Policy": _ANIMATION_POLICY},
    )
