"""
Module responsible for loading and managing application configuration from environment variables.

Functions:
- _parse_optional_date: A helper function to parse optional date strings from environment variables, supporting multiple formats 
    and returning None if parsing fails or if the input is empty.
- Settings: A dataclass that encapsulates all configuration settings for the application, with defaults for local development 
    and parsing logic for optional date overrides.
"""

import logging
import os
from dataclasses import dataclass
from datetime import date, datetime

from dotenv import load_dotenv

from app.constants import DATE_FORMATS, LOCAL_ENVS # type: ignore

load_dotenv()
logger = logging.getLogger(__name__)


def _parse_optional_date(value: str | None) -> date | None:
    """
    Parse an optional date string from the environment variable. Supports multiple formats.

    Args:
        value: The date string to parse, or None if not set.
    
    Returns:
        A date object if parsing is successful, or None if the input is None, empty, or cannot be parsed.
    """

    if value is None or not value.strip():
        return None

    cleaned = value.strip()
    
    for fmt in DATE_FORMATS: # type: ignore
        try:
            return date.fromisoformat(cleaned) if fmt == "%Y-%m-%d" else datetime.strptime(cleaned, fmt).date() # type: ignore
        except ValueError:
            continue

    logger.warning(
        "Could not parse date override '%s'. Supported formats: YYYY-MM-DD, DD/MM/YYYY, DD.MM.YYYY.",
        cleaned,
    )
    return None


@dataclass(frozen=True)
class Settings:
    """
    Application configuration loaded from environment variables, with defaults for local development.
    """

    # Environment
    app_env: str = os.getenv("APP_ENV", "dev")

    # Database configuration
    database_url: str = os.getenv(
        "DATABASE_URL",
        "postgresql://postgres:postgres@localhost:5433/danube_dataflow",
    )

    # Scheduler configuration
    scheduler_hour: int = int(os.getenv("SCHEDULER_HOUR", "7"))
    scheduler_minute: int = int(os.getenv("SCHEDULER_MINUTE", "0"))

    # YouTube scraping
    chamber_of_deputies_channel_id: str = os.getenv(
        "CHAMBER_OF_DEPUTIES_CHANNEL_ID", "UCg1MUv0UXjOQfnQ50SsKBMg"
    )
    senate_youtube_channel_id: str = os.getenv(
        "SENATE_YOUTUBE_CHANNEL_ID", "UCpZswGPkx4fBwaZ_U5scXDw"
    )
    youtube_target_date_override: date | None = _parse_optional_date(
        os.getenv("YOUTUBE_TARGET_DATE_OVERRIDE")
    )
    chamber_target_date_override: date | None = _parse_optional_date(
        os.getenv("CHAMBER_TARGET_DATE_OVERRIDE")
    )
    senate_target_date_override: date | None = _parse_optional_date(
        os.getenv("SENATE_TARGET_DATE_OVERRIDE")
    )
    youtube_api_key: str = os.getenv("YOUTUBE_API_KEY", "")

    # AI summarisation
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")


    # Transcription — AssemblyAI
    assemblyai_api_key: str = os.getenv("ASSEMBLYAI_API_KEY", "")

    # Email delivery — SMTP
    smtp_host: str = os.getenv("SMTP_HOST", "smtp.gmail.com")
    smtp_port: int = int(os.getenv("SMTP_PORT", "587"))
    smtp_user: str = os.getenv("SMTP_USER", "")
    smtp_password: str = os.getenv("SMTP_PASSWORD", "")
    email_from: str = os.getenv("EMAIL_FROM", "")
    email_recipients: str = os.getenv("EMAIL_RECIPIENTS", "")

    # ffmpeg location for yt-dlp (if not in PATH)
    ffmpeg_location: str | None = os.getenv("FFMPEG_LOCATION", None)

    @property
    def is_cloud(self) -> bool:
        """
        True when running outside the local dev environment.
        """

        return self.app_env.lower() not in LOCAL_ENVS

    @property
    def recipient_list(self) -> list[str]:
        """
        Parse the comma-separated email_recipients string into a list of email addresses.
        """

        return [e.strip() for e in self.email_recipients.split(",") if e.strip()]

settings = Settings()
