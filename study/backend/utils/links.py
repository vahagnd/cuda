"""Links in the course's Markdown documents."""

import re
from pathlib import Path
from urllib.parse import unquote

_LINK = re.compile(r"\]\(\s*<?([^)\s>]+)")
_EXTERNAL = re.compile(r"^([a-z][a-z0-9+.-]*:|//)", re.IGNORECASE)


def find_links(text: str) -> list[str]:
    """List the targets of a document's inline links and images.

    Parameters
    ----------
    text : str
        Markdown text.

    Returns
    -------
    list[str]
        The targets as written, in order, e.g. ``["../GLOSSARY.md", "template.cu"]``.
    """
    return _LINK.findall(text)


def is_external(link: str) -> bool:
    """Tell whether a link leaves the course (``https:``, ``mailto:``, ...).

    Parameters
    ----------
    link : str
        Link target as written.

    Returns
    -------
    bool
        True for a link with a scheme or a host.
    """
    return _EXTERNAL.match(link) is not None


def resolve_link(link: str, document_path: Path, course_dir: Path) -> tuple[Path | None, str]:
    """Resolve a link in a document to a file of the course.

    Parameters
    ----------
    link : str
        Link target as written, e.g. ``"../PERFORMANCE.md#2-occupancy"``.
    document_path : Path
        The document holding the link.
    course_dir : Path
        The course folder, resolved.

    Returns
    -------
    tuple[Path | None, str]
        The file (None for an external link, or a path outside the course) and the anchor (``""`` for none). A link
        with only an anchor resolves to the document itself.
    """
    if is_external(link):
        return None, ""
    target, _, anchor = link.partition("#")
    path = (document_path.parent / unquote(target)).resolve() if target else document_path
    return (path if path.is_relative_to(course_dir) else None), unquote(anchor)
