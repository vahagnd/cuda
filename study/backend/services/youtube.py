"""YouTube videos per lesson, listed by hand in the videos file and embedded with YouTube's player."""

import logging
import re
from pathlib import Path

from utils.data_files import read_json

from services.entries import VideoEntry

logger = logging.getLogger(__name__)

# A YouTube video id, alone or inside a watch, youtu.be, embed or shorts URL.
_YOUTUBE_ID = re.compile(r"(?:^|v=|youtu\.be/|/embed/|/shorts/)(?P<id>[\w-]{11})(?:$|[?&#])")


def read_videos(videos_file: Path | None) -> dict[str, list[VideoEntry]]:
    """Read the videos file.

    The file is a JSON object ``{"<lesson key>": [video, ...]}``; each video is
    ``{"youtube": "<id or URL>", "title": str, "channel"?: str, "duration"?: seconds, "section"?: heading}``.
    Videos are numbered from 1 in list order. A broken entry is skipped with a warning; the rest still load.

    Parameters
    ----------
    videos_file : Path | None
        The videos file.

    Returns
    -------
    dict[str, list[VideoEntry]]
        Each lesson key's videos.
    """
    videos: dict[str, list[VideoEntry]] = {}
    for key, items in read_json(videos_file, "videos", dict).items():
        if not isinstance(items, list):
            logger.warning("Read videos skipped a lesson: not a list: key=%s", key)
            continue
        entries: list[VideoEntry] = []
        for item in items:
            entry = _parse_video(item, number=len(entries) + 1)
            if entry is None:
                logger.warning("Read videos skipped an entry: key=%s entry=%r", key, item)
                continue
            entries.append(entry)
        videos[str(key)] = entries
    return videos


def _parse_video(item: object, number: int) -> VideoEntry | None:
    if not isinstance(item, dict):
        return None
    match = _YOUTUBE_ID.search(str(item.get("youtube", "")).strip())
    title = str(item.get("title", "")).strip()
    if match is None or not title:
        return None
    duration = item.get("duration")
    return VideoEntry(
        number=number,
        title=title,
        youtube_id=match["id"],
        duration=float(duration) if isinstance(duration, int | float) and duration > 0 else None,
        section=str(item.get("section") or "").strip() or None,
        channel=str(item.get("channel") or "").strip() or None,
    )
