"""
Tests for the YouTube videos file and the main channels.
Cases: TC-YOUTUBE-001 to TC-YOUTUBE-003
"""

from pathlib import Path

import pytest
from conftest import Sample
from fastapi.testclient import TestClient
from services.catalog import CourseCatalog
from services.youtube import read_videos

pytestmark = [pytest.mark.youtube]


def test_tc_youtube_001_videos_file(tmp_path: Path):
    """TC-YOUTUBE-001: Video ids are read from ids or URLs; broken entries are skipped, the rest are numbered."""
    videos_file = tmp_path / "videos.json"
    videos_file.write_text(
        """{"lesson": [
            {"youtube": "https://www.youtube.com/watch?v=exampleVid1&t=10", "title": "A"},
            {"youtube": "not an id", "title": "Broken"},
            {"youtube": "https://youtu.be/exampleVid2", "title": "B", "section": " ", "duration": "long"},
            {"youtube": "exampleVid2"}
        ], "other": "not a list"}""",
        encoding="utf-8",
    )
    videos = read_videos(videos_file)
    assert list(videos) == ["lesson"]
    assert [(v.number, v.youtube_id, v.title) for v in videos["lesson"]] == [
        (1, "exampleVid1", "A"),
        (2, "exampleVid2", "B"),
    ]
    second = videos["lesson"][1]
    assert (second.section, second.duration, second.channel) == (None, None, None)
    assert read_videos(tmp_path / "missing.json") == {}


def test_tc_youtube_002_lesson_videos(client: TestClient, sample: Sample):
    """TC-YOUTUBE-002: Get lesson - videos carry their YouTube id, channel and section number."""
    first, second = client.get(f"/api/lessons/{sample.slugs[0]}").json()["videos"]
    assert (first["youtube_id"], first["duration"], first["section"]) == ("exampleVid0", 65.0, 2)
    assert (second["youtube_id"], second["channel"], second["duration"]) == ("aaaaaaaaaaa", "Somebody Else", None)


def test_tc_youtube_003_main_channels(catalog: CourseCatalog, sample: Sample):
    """TC-YOUTUBE-003: Videos from other channels are marked when main channels are set; with none, none are."""
    first, second = catalog.get_one_or_none(sample.slugs[0]).videos
    if sample.settings.main_channels:
        assert catalog.is_main_channel(first)
        assert not catalog.is_main_channel(second)
    unmarked = CourseCatalog(catalog.get_all(), ())
    assert unmarked.is_main_channel(first)
    assert unmarked.is_main_channel(second)
