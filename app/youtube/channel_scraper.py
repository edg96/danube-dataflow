"""
Module responsible for scraping data about the Chamber of Deputies and the Senate from the official website of the Romanian Government.

Functions:
- fetch_session_videos_for_date: Fetch session videos from configured YouTube channels for one exact target date.
- _fetch_one_via_ytdlp: Fetch videos from the YouTube channel configured for the specified body using yt-dlp, and return the first video that 
    matches the target session date.
- _build_video: Construct a SessionVideo object from the provided video metadata, including parsing the session date from the title.
- _matches_session_video: Determine if a given video title matches the expected patterns for parliamentary session videos of the specified body.
- _matches_target_date: Check if the session date of the given video matches the target date.
- _parse_session_date: Parse the session date from the video title by first extracting the raw date substring and then normalising and parsing 
    it into a date object.
- _extract_raw_session_date: Extract the raw session date substring from the video title using body-specific regex patterns.
- _normalise_raw_session_date: Normalise the raw session date string by replacing Romanian month names with English ones, removing extra 
    whitespace and standardising delimiters.
"""

import logging
import re
from typing import Any, cast
from datetime import date, datetime, timezone

from app.constants.general import ROMANIAN_MONTHS, DEFAULT_YTDLP_SCAN_LIMIT
from app.constants.formatters import BODY_CONFIG
from app.youtube.schemas import SessionBody, SessionVideo

# Guard clause to ensure yt-dlp is installed. Yt-dlp is critical for scraping YouTube channels. The scraper cannot function without it.
try:
    import yt_dlp
except ImportError as exc:
    raise RuntimeError(
        "yt-dlp is not installed. Add yt-dlp via poetry (poetry add yt-dlp)."
    ) from exc


logger = logging.getLogger(__name__)


def fetch_session_videos_for_date(
    target_date: date,
    bodies: tuple[SessionBody, ...] = ("chamber_of_deputies", "senate"),
) -> list[SessionVideo]:
    """
    Fetch session videos from configured YouTube channels for one exact target date.
    
    Args:
        target_date: The date for which to fetch session videos. Only videos with a session date matching this target date will be returned.
        bodies: A tuple of SessionBody values indicating which parliamentary bodies to fetch videos for. Defaults to both "chamber_of_deputies" and "senate".

    Returns:
        A list of SessionVideo objects representing the videos that match the target date for the specified bodies.
    """

    collected: list[SessionVideo] = []

    for body in bodies:
        config = BODY_CONFIG.get(body)
        if not config:
            logger.warning("Unknown YouTube body configuration: %s", body)
            continue

        video = _fetch_one_via_ytdlp(body=body, target_date=target_date)

        if video is None:
            logger.info(
                "No %s session video matched target date %s.",
                config["label"],
                target_date.isoformat(),
            )
            continue

        collected.append(video)

    collected.sort(key=lambda video: video.published_at, reverse=True)
    return collected


def _fetch_one_via_ytdlp(body: SessionBody, target_date: date) -> SessionVideo | None:
    """
    Fetch videos from the YouTube channel configured for the specified body using yt-dlp, and return the first video that matches the target session date.
    
    Args:
        body: The parliamentary body (chamber_of_deputies or senate) to determine which YouTube channel and title patterns to use for  fetching and matching videos.
        target_date: The date to match the session date of the videos against. Only videos with a session date equal to this target date will  be considered a match.
    
    Returns:
        A SessionVideo object representing the first video that matches the target session date for the specified body, or None if no matching video is found.
    """
    
    config = BODY_CONFIG[body]

    logger.info(
        "🔵 Searching %s for session video on %s",
        config["label"],
        target_date.strftime("%d.%m.%Y"),
    )

    ydl_opts = cast(
        Any,
        {
            "quiet": True,
            "extract_flat": "in_playlist",
            "playlistend": DEFAULT_YTDLP_SCAN_LIMIT,
        },
    )

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(config["channel_url"], download=False)
        entries = (info or {}).get("entries", []) or []

        for entry in entries:
            title = entry.get("title", "")

            if not _matches_session_video(title, body):
                continue

            upload_date = entry.get("upload_date")
            published_at = (
                datetime.strptime(upload_date, "%Y%m%d").replace(tzinfo=timezone.utc)
                if upload_date
                else datetime.now(timezone.utc)
            )

            video = _build_video(
                body=body,
                video_id=entry["id"],
                title=title,
                published_at=published_at,
                duration_seconds=entry.get("duration"),
                thumbnail_url=entry.get("thumbnail"),
            )

            logger.info(
                "[%s] matched title, parsed session date=%s, target date=%s, video_id=%s",
                body,
                video.session_date,
                target_date,
                video.video_id,
            )

            if _matches_target_date(video, target_date):
                logger.info(
                    "[%s] exact target-date match found: %s (%s)",
                    body,
                    video.title,
                    video.video_id,
                )
                return video

    return None


def _build_video(
    *,
    body: SessionBody,
    video_id: str,
    title: str,
    published_at: datetime,
    description: str | None = None,
    duration_seconds: int | None = None,
    thumbnail_url: str | None = None,
) -> SessionVideo:
    """
    Construct a SessionVideo object from the provided video metadata, including parsing the session date from the title.
    
    Args:
        body: The parliamentary body (chamber_of_deputies or senate) the video belongs to.
        video_id: The unique identifier of the YouTube video.
        title: The title of the YouTube video, which is expected to contain the session date.
        published_at: The datetime when the video was published on YouTube.
        description: The description text of the YouTube video, if available.
        duration_seconds: The duration of the video in seconds, if available.
        thumbnail_url: The URL of the video's thumbnail image, if available.
    
    Returns:
        A SessionVideo object populated with the provided metadata and the parsed session date.
    """
    
    return SessionVideo(
        video_id=video_id,
        title=title,
        body=body,
        published_at=published_at,
        description=description,
        duration_seconds=duration_seconds,
        thumbnail_url=thumbnail_url,
        session_date=_parse_session_date(title, body),
    )


def _matches_target_date(video: SessionVideo, target_date: date) -> bool:
    """
    Check if the session date of the given video matches the target date.
    
    Args:
        video: The SessionVideo object containing the parsed session date to compare against the target date.
        target_date: The date to match the video's session date against.
    
    Returns:
        True if the video's session date matches the target date, False otherwise.
    """

    return video.session_date == target_date


def _matches_session_video(title: str, body: SessionBody) -> bool:
    """
    Determine if a given video title matches the expected patterns for parliamentary session videos of the specified body.
    
    Args:
        title: The video title to evaluate.
        body: The parliamentary body (chamber_of_deputies or senate) to determine which patterns to apply for matching.
    
    Returns:
        True if the title matches the expected patterns for a session video of the specified body, False otherwise.
    """

    return _extract_raw_session_date(title, body) is not None


def _parse_session_date(title: str, body: SessionBody) -> date | None:
    """
    Parse the session date from the video title by first extracting the raw date substring and then normalising and parsing it into a date object.
    
    Args:
        title: The video title string from which to parse the session date.
        body: The parliamentary body (chamber_of_deputies or senate) to determine which regex patterns and date formats to apply for parsing the session date.
    
    Returns:
        A date object representing the session date if parsing is successful, or None if the date cannot be parsed.
    """
    
    raw_date = _extract_raw_session_date(title, body)
    if not raw_date:
        return None

    cleaned = _normalise_raw_session_date(raw_date)
    for fmt in BODY_CONFIG[body]["date_formats"]:
        try:
            return datetime.strptime(cleaned, fmt).date()
        except ValueError:
            continue
    return None


def _extract_raw_session_date(title: str, body: SessionBody) -> str | None:
    """
    Extract the raw session date substring from the video title using body-specific regex patterns.
    
    Args:
        title: The video title string from which to extract the session date.
        body: The parliamentary body (chamber_of_deputies or senate) to determine which regex patterns to apply for date extraction.
    
    Returns:
        The raw session date substring if a match is found, or None if no date could be extracted.
    """

    for pattern in BODY_CONFIG[body]["title_patterns"]:
        match = pattern.search(title)
        if match:
            return next((group for group in match.groups() if group), None)
    return None


def _normalise_raw_session_date(raw_date: str) -> str:
    """
    Normalise the raw session date string by replacing Romanian month names with English ones, removing extra 
    whitespace and standardising delimiters.

    Args:
        raw_date: The raw date string extracted from the video title, which may contain Romanian month names and various formatting inconsistencies.

    Returns:
        A cleaned and normalised date string with English month names, suitable for parsing with datetime.strptime.
    """

    cleaned = re.sub(r"\s+", " ", raw_date).strip().rstrip(".")
    for ro_month, en_month in ROMANIAN_MONTHS.items():
        cleaned = re.sub(ro_month, en_month, cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"(\d)\.(\d)", r"\1.\2", cleaned)
    cleaned = cleaned.replace(". ", " ")
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned
