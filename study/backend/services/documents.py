"""The course's Markdown documents as HTML, split into sections, with links that work inside the app."""

import logging
import re
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from functools import lru_cache
from html import escape
from pathlib import Path
from urllib.parse import quote

from markdown_it import MarkdownIt
from markdown_it.token import Token
from settings import study_settings
from utils.links import is_external, resolve_link

from services.catalog import CourseCatalog, get_course_catalog
from services.entries import LessonEntry
from services.highlight import highlight_code

logger = logging.getLogger(__name__)

IMAGE_SUFFIXES = frozenset({".svg", ".png", ".jpg", ".jpeg", ".gif", ".webp"})
# Ids in a document get this prefix, so a heading can't clash with an element of the page itself.
ID_PREFIX = "doc-"

_NOT_IN_ANCHOR = re.compile(r"[^\w\- ]")
_HTML_ID = re.compile(r"(<[a-zA-Z][^>]*?\s)(?:id|name)=\"([^\"]+)\"")
_SECTION_TAG = "h2"


@dataclass(frozen=True)
class Document:
    """A rendered document."""

    # The file's modification time (ns), so a changed file is rendered again.
    version: int
    html: str
    # Section titles; section 1 is the document's title and everything before its first "##" heading.
    sections: tuple[str, ...]
    # Images the document shows, by their path in the course folder: the only ones the media route serves.
    images: dict[str, Path]

    def find_section_or_none(self, heading: str | None) -> int | None:
        """Find a section by its heading.

        Parameters
        ----------
        heading : str | None
            The heading as shown, e.g. ``"Grid-Stride Loops"`` (case ignored).

        Returns
        -------
        int | None
            The 1-based section number, or None if there is no such section.
        """
        if heading is None:
            return None
        wanted = heading.casefold()
        return next((number for number, title in enumerate(self.sections, 1) if title.casefold() == wanted), None)


class DocumentStore:
    """Renders the lessons' documents and keeps each one until its file changes."""

    def __init__(self, catalog: CourseCatalog, course_dir: Path) -> None:
        """Initialize the DocumentStore.

        Parameters
        ----------
        catalog : CourseCatalog
            Course catalog; links between its lessons' documents stay inside the app.
        course_dir : Path
            The course folder. It is only read.
        """
        self.course_dir = course_dir.resolve()
        self._slugs = {lesson.document_path: lesson.slug for lesson in catalog.get_all()}
        self._documents: dict[str, Document] = {}
        self._markdown = MarkdownIt("gfm-like", {"html": True})
        # Only full URLs become links by themselves: "template.cu" and "README.md" look like web addresses too.
        self._markdown.linkify.set({"fuzzy_link": False, "fuzzy_email": False})

    def get_one_or_none(self, lesson: LessonEntry) -> Document | None:
        """Get a lesson's document, rendered again if its file changed.

        Parameters
        ----------
        lesson : LessonEntry
            The lesson.

        Returns
        -------
        Document | None
            The rendered document, or None if its file can't be read.
        """
        try:
            version = lesson.document_path.stat().st_mtime_ns
            cached = self._documents.get(lesson.slug)
            if cached is not None and cached.version == version:
                return cached
            text = lesson.document_path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as error:
            logger.warning("Read document failed: slug=%s error=%s", lesson.slug, error)
            return None
        document = self._render(lesson, text, version)
        self._documents[lesson.slug] = document
        logger.info("Rendered document: slug=%s sections=%s", lesson.slug, len(document.sections))
        return document

    def _render(self, lesson: LessonEntry, text: str, version: int) -> Document:
        env: dict[str, object] = {}
        tokens = self._markdown.parse(text, env)
        images: dict[str, Path] = {}
        _add_heading_ids(tokens)
        for token in tokens:
            if token.type == "html_block":
                token.content = _prefix_ids(token.content)
            for child in token.children or ():
                if child.type == "link_open":
                    self._rewrite_link(child, lesson)
                elif child.type == "image":
                    self._rewrite_image(child, lesson, images)
                elif child.type == "html_inline":
                    child.content = _prefix_ids(child.content)

        titles = [lesson.title]
        html = []
        for number, part in enumerate(_split_sections(tokens), start=1):
            if number > 1:
                titles.append(_plain_text(part[1]))
            body = "".join(self._render_tokens(part, env))
            html.append(f'<section class="doc-section" data-section="{number}">\n{body}</section>\n')
        return Document(version=version, html="".join(html), sections=tuple(titles), images=images)

    def _render_tokens(self, tokens: list[Token], env: dict[str, object]) -> list[str]:
        # Code and tables are drawn here; everything else by markdown-it.
        html = []
        start = 0
        for index, token in enumerate(tokens):
            if token.type not in {"fence", "code_block", "table_open", "table_close"}:
                continue
            html.append(self._markdown.renderer.render(tokens[start:index], self._markdown.options, env))
            start = index + 1
            if token.type == "table_open":
                html.append('<div class="table-scroll"><table>\n')
            elif token.type == "table_close":
                html.append("</table></div>\n")
            else:
                language = (token.info.split() or [""])[0]
                html.append(f'<pre class="code"><code>{highlight_code(token.content, language)}</code></pre>\n')
        html.append(self._markdown.renderer.render(tokens[start:], self._markdown.options, env))
        return html

    def _rewrite_link(self, token: Token, lesson: LessonEntry) -> None:
        link = str(token.attrGet("href") or "")
        if is_external(link):
            token.attrs = {"href": link, "target": "_blank", "rel": "noopener"}
            return
        path, anchor = resolve_link(link, lesson.document_path, self.course_dir)
        slug = self._slugs.get(path) if path is not None else None
        # The page's script follows the data-* attributes (document.js); href makes "open in a new tab" work.
        if slug is not None:
            token.attrs = {"href": f"#/{slug}", "data-lesson": slug, "data-anchor": anchor}
        elif path in lesson.code_paths:
            token.attrs = {"href": f"#/{lesson.slug}", "data-code": str(lesson.code_paths.index(path) + 1)}
        elif path in lesson.animation_paths:
            number = lesson.animation_paths.index(path) + 1
            token.attrs = {
                "href": f"/media/lessons/{lesson.slug}/animations/{number}",
                "data-animation": str(number),
            }
        else:
            logger.warning("Document links to a file the app doesn't show: slug=%s link=%s", lesson.slug, link)
            token.attrs = {"class": "dead-link", "title": f"Not shown in the app: {link}"}

    def _rewrite_image(self, token: Token, lesson: LessonEntry, images: dict[str, Path]) -> None:
        link = str(token.attrGet("src") or "")
        if is_external(link):
            return
        path, _ = resolve_link(link, lesson.document_path, self.course_dir)
        if path is None or path.suffix.lower() not in IMAGE_SUFFIXES or not path.is_file():
            logger.warning("Document shows an image that doesn't exist: slug=%s image=%s", lesson.slug, link)
            return
        name = path.relative_to(self.course_dir).as_posix()
        images[name] = path
        token.attrSet("src", f"/media/lessons/{lesson.slug}/images/{quote(name)}")


def make_anchor(heading: str) -> str:
    """Turn a heading into its anchor, the way GitHub does (letters of any alphabet are kept).

    Parameters
    ----------
    heading : str
        The heading's plain text, e.g. ``"Functions · Ֆունկցիաներ"``.

    Returns
    -------
    str
        The anchor, e.g. ``"functions--ֆունկցիաներ"``.
    """
    return _NOT_IN_ANCHOR.sub("", heading.strip().lower()).replace(" ", "-")


def _add_heading_ids(tokens: list[Token]) -> None:
    seen: Counter[str] = Counter()
    for index, token in enumerate(tokens):
        if token.type != "heading_open":
            continue
        anchor = make_anchor(_plain_text(tokens[index + 1]))
        repeat = seen[anchor]
        seen[anchor] += 1
        # Escaped by the renderer.
        token.attrSet("id", f"{ID_PREFIX}{anchor}-{repeat}" if repeat else f"{ID_PREFIX}{anchor}")


def _plain_text(inline: Token) -> str:
    return "".join(child.content for child in inline.children or () if child.type in {"text", "code_inline"})


def _split_sections(tokens: Sequence[Token]) -> list[list[Token]]:
    parts: list[list[Token]] = [[]]
    for token in tokens:
        if token.type == "heading_open" and token.tag == _SECTION_TAG and token.level == 0:
            parts.append([])
        parts[-1].append(token)
    return parts


def _prefix_ids(html: str) -> str:
    return _HTML_ID.sub(lambda match: f'{match[1]}id="{ID_PREFIX}{escape(match[2])}"', html)


@lru_cache(maxsize=1)
def get_document_store() -> DocumentStore:
    """Build the document store once and reuse it.

    Returns
    -------
    DocumentStore
        The documents of the shared catalog's lessons.
    """
    return DocumentStore(get_course_catalog(), study_settings.course_dir)
