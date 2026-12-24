"""
API tests for the app shell: health check and the static frontend.
Cases: TC-APP-001 to TC-APP-004
"""

import pytest
from fastapi.testclient import TestClient
from settings import StudySettings

pytestmark = [pytest.mark.app]


def test_tc_app_001_health(client: TestClient):
    """TC-APP-001: Health check answers ok."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_tc_app_002_frontend_uncached(client: TestClient):
    """TC-APP-002: The page and its files are served with no-cache, so a reload picks up edits."""
    for url in ("/", "/js/main.js", "/css/app.css"):
        response = client.get(url)
        assert response.status_code == 200, url
        assert response.headers["cache-control"] == "no-cache", url
    assert "{{" not in client.get("/").text  # every placeholder was filled in


def test_tc_app_003_tabs(client: TestClient):
    """TC-APP-003: Every page has the same tabs (or none, without other pages)."""
    pages = ["/"]
    pages.append("/exam.html")
    pages.append("/prerequisites.html")
    tabs = []
    tabs.append('id="lessons-tab"')
    tabs.append('id="exam-tab"')
    tabs.append('id="prerequisites-tab"')
    for page in pages:
        text = client.get(page).text
        for tab in tabs:
            assert tab in text, (page, tab)
        assert ('class="tabs"' in text) == bool(tabs), page


def test_tc_app_004_empty_variables_keep_defaults(monkeypatch: pytest.MonkeyPatch):
    """TC-APP-004: An empty STUDY_* variable (as copied from .env.example) keeps the default folder."""
    monkeypatch.setenv("STUDY_COURSE_DIR", "")
    settings = StudySettings(_env_file=None)
    assert settings.course_dir == StudySettings.model_fields["course_dir"].default
