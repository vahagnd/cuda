"""Study app settings."""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# study/ (the folder that holds backend/ and frontend/) and the repo root above it.
STUDY_DIR = Path(__file__).resolve().parent.parent
REPO_DIR = STUDY_DIR.parent
# The app's own content files, edited by hand (or by Claude), read once per process.
DATA_DIR = STUDY_DIR / "data"


class StudySettings(BaseSettings):
    """Study app settings read from ``STUDY_*`` variables (and ``study/.env`` if present)."""

    # An empty variable (as in .env.example) keeps the default instead of becoming the path ".".
    model_config = SettingsConfigDict(
        env_prefix="STUDY_",
        case_sensitive=False,
        env_file=STUDY_DIR / ".env",
        env_ignore_empty=True,
    )

    # The course's own files. The app only reads them, never writes, renames or deletes anything there.
    course_dir: Path = REPO_DIR
    # Lesson videos: {"<lesson key>": [{"youtube": "<id or URL>", "title": ..., ...}]}.
    videos_file: Path = DATA_DIR / "videos.json"
    # The main video channels (see AGENTS.md). Videos from any other channel are marked; with none, nothing is.
    main_channels: tuple[str, ...] = ()
    # Mock exam: practice questions per lesson: {"<lesson key>": [{"type": "choice" | "open", ...}]}.
    exam_file: Path = DATA_DIR / "exam_questions.json"
    # What to know before the course: [{"key": ..., "title": ..., "level": "must" | "helpful", ...}].
    prerequisites_file: Path = DATA_DIR / "prerequisites.json"
    frontend_dir: Path = STUDY_DIR / "frontend"
    host: str = "127.0.0.1"
    port: int = 8003


study_settings = StudySettings()
