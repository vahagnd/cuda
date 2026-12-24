"""
API tests for the media routes.
Cases: TC-MEDIA-001 to TC-MEDIA-004
"""

import pytest
from conftest import Sample
from fastapi.testclient import TestClient

pytestmark = [pytest.mark.media]


def test_tc_media_001_image(client: TestClient):
    """TC-MEDIA-001: Image - served with its type, checked again on each load."""
    response = client.get("/media/lessons/day01/images/day01/pic.svg")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("image/svg+xml")
    assert response.headers["cache-control"] == "no-cache"


def test_tc_media_002_blocked_paths(client: TestClient):
    """TC-MEDIA-002: Image - only the ones the document shows; no other file, inside or outside the course."""
    for name in (
        "day01/unused.svg",
        "day01/README.md",
        "../secret.txt",
        "%2e%2e/secret.txt",
        "day01/%2e%2e/%2e%2e/secret.txt",
        "%2Fetc%2Fpasswd",
    ):
        assert client.get(f"/media/lessons/day01/images/{name}").status_code == 404, name
    assert client.get("/media/lessons/day10/images/day01/pic.svg").status_code == 404
    assert client.get("/media/lessons/nope/images/day01/pic.svg").status_code == 404


def test_tc_media_003_animation(client: TestClient):
    """TC-MEDIA-003: Animation - an HTML page that is always sandboxed; an unknown one is 404."""
    response = client.get("/media/lessons/day01/animations/1")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert response.headers["content-security-policy"] == "sandbox allow-scripts"
    assert response.text.startswith("<!DOCTYPE html><title>Play</title>")
    assert 'a[href$=".md"]' in response.text  # its links back to the README are hidden
    for url in ("day01/animations/0", "day01/animations/2", "day10/animations/1", "nope/animations/1"):
        assert client.get(f"/media/lessons/{url}").status_code == 404, url


def test_tc_media_004_course_untouched(client: TestClient, sample: Sample):
    """TC-MEDIA-004: Nothing is ever written into the course folder."""
    before = {path: path.stat().st_mtime_ns for path in sample.course_dir.rglob("*")}
    for slug in sample.slugs:
        client.get(f"/api/lessons/{slug}")
        client.get(f"/api/lessons/{slug}/code/1")
    assert {path: path.stat().st_mtime_ns for path in sample.course_dir.rglob("*")} == before
