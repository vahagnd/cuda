"""Reading the app's hand-edited JSON data files."""

import json
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


def read_json(path: Path | None, what: str, kind: type[dict] | type[list]) -> dict | list:
    """Read a JSON data file whose top level is an object or a list.

    A missing file gives an empty value; a broken one is logged as a warning and also gives an empty value, so the
    app keeps working with what it has.

    Parameters
    ----------
    path : Path | None
        The file, or None for none.
    what : str
        What the file holds, for the log, e.g. ``"titles"``.
    kind : type[dict] | type[list]
        The expected top-level type.

    Returns
    -------
    dict | list
        The file's contents, or an empty ``kind()``.
    """
    if path is None or not path.is_file():
        return kind()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        logger.warning("Read %s failed: file=%s", what, path, exc_info=True)
        return kind()
    if not isinstance(data, kind):
        logger.warning("Read %s failed: not a JSON %s: file=%s", what, kind.__name__, path)
        return kind()
    return data
