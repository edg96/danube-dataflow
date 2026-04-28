"""
Module responsible for orchestrating the YouTube pipeline, which includes fetching session videos, transcribing 
them, summarising the content and storing the results in the database.

Functions:
- run_youtube_pipeline: Main function to run the YouTube pipeline. This function orchestrates the entire process of fetching session 
    videos, transcribing them, summarising the content and saving the summaries to the database.
- _ensure_tables: Ensure that the necessary database tables exist before running the pipeline.
- _default_yesterday: Helper function to calculate yesterday's date in UTC.
- _already_processed: Check if a video has already been processed by looking for an existing summary in the database.
- _fetch_existing_summary: Fetch an existing summary for a given video ID from the database, if it exists and is valid.
- _save_summary: Save a SessionSummary object to the database. If a summary for the same video_id already exists, it will be updated.
"""

import logging
from datetime import datetime, timedelta, timezone

from pydantic import ValidationError
from sqlalchemy import text

from app.config import settings 
from app.db.postgres import engine, get_session
from app.models.postgres.base import Base
from app.models.postgres.summary import SessionSummaryModel
from app.youtube.channel_scraper import fetch_session_videos_for_date
from app.youtube.schemas import SessionSummary, SessionVideo
from app.youtube.summariser import summarise_session
from app.youtube.transcriber import transcribe_video

logger = logging.getLogger(__name__)


def run_youtube_pipeline() -> list[SessionSummary]:
    """
    Main function to run the YouTube pipeline. This function orchestrates the entire process of fetching session videos,
    transcribing them, summarising the content and saving the summaries to the database.
    
    Returns:
        A list of SessionSummary objects representing the summaries generated for the processed session videos.
    """
    
    if not settings.gemini_api_key:
        logger.warning(
            "⛔ Gemini API key missing — skipping YouTube pipeline before download/transcription."
        )
        return []

    if not settings.assemblyai_api_key:
        logger.warning(
            "⛔ AssemblyAI API key missing — skipping YouTube pipeline before download/transcription."
        )
        return []

    _ensure_tables()

    yesterday = _default_yesterday()
    chamber_target_date = (
        settings.chamber_target_date_override
        or settings.youtube_target_date_override
        or yesterday
    )
    senate_target_date = (
        settings.senate_target_date_override
        or settings.youtube_target_date_override
        or yesterday
    )

    logger.info(
        "YouTube target dates resolved: chamber=%s | senate=%s",
        chamber_target_date,
        senate_target_date,
    )

    all_videos: list[SessionVideo] = []
    all_videos.extend(
        fetch_session_videos_for_date(
            target_date=chamber_target_date,
            bodies=("chamber_of_deputies",),
        )
    )
    all_videos.extend(
        fetch_session_videos_for_date(
            target_date=senate_target_date,
            bodies=("senate",),
        )
    )

    if not all_videos:
        logger.info("No session videos found for configured body target dates.")
        return []

    logger.info("Found %d session video(s) to process.", len(all_videos))
    summaries: list[SessionSummary] = []

    for video in all_videos:
        if _already_processed(video.video_id):
            logger.info("Skipping already-summarised video: %s", video.video_id)
            existing = _fetch_existing_summary(video.video_id)
            if existing:
                summaries.append(existing)
                continue

            logger.warning(
                "Existing summary row for %s is invalid. Reprocessing video.",
                video.video_id,
            )

        logger.info("Processing %s video: %s", video.body, video.video_id)

        transcript = transcribe_video(video.video_id)
        if not transcript:
            logger.warning("Could not transcribe %s — skipping.", video.video_id)
            continue

        summary = summarise_session(video, transcript)
        if not summary:
            logger.warning("Could not summarise %s — skipping.", video.video_id)
            continue

        _save_summary(summary)
        summaries.append(summary)
        logger.info(
            "Summary saved for video: %s (%s)",
            video.video_id,
            summary.session_date,
        )

    logger.info(
        "YouTube pipeline complete — %d summary/summaries generated.",
        len(summaries),
    )
    return summaries


def _ensure_tables() -> None:
    """
    Ensure that the necessary database tables exist before running the pipeline.
    """
    
    Base.metadata.create_all(bind=engine)


def _default_yesterday():
    """
    Helper function to calculate yesterday's date in UTC.
    """
    return (datetime.now(timezone.utc) - timedelta(days=1)).date()


def _already_processed(video_id: str) -> bool:
    """
    Check if a video has already been processed by looking for an existing summary in the database.
    
    Args:
        video_id: The unique identifier of the YouTube video to check.
    
    Returns:
        True if a summary for the video already exists in the database, False otherwise.
    """

    with get_session() as session:
        result = session.execute(
            text("SELECT 1 FROM session_summaries WHERE video_id = :vid LIMIT 1"),
            {"vid": video_id},
        )
        return result.fetchone() is not None


def _fetch_existing_summary(video_id: str) -> SessionSummary | None:
    """
    Fetch an existing summary for a given video ID from the database, if it exists and is valid.

    Args:
        video_id: The unique identifier of the YouTube video for which to fetch the existing summary.

    Returns:
        A SessionSummary object if a valid summary exists in the database for the given video ID or None if no valid summary is found.
    """

    try:
        with get_session() as session:
            result = session.execute(
                text("SELECT * FROM session_summaries WHERE video_id = :vid LIMIT 1"),
                {"vid": video_id},
            )
            row = result.mappings().fetchone()
            if not row:
                return None

            return SessionSummary(
                video_id=row["video_id"],
                session_date=row["session_date"],
                summary=row["summary"],
                body=row["body"],
                key_topics=row["key_topics"] or [],
                deputies_mentioned=row["deputies_mentioned"] or [],
                decisions_made=row["decisions_made"] or [],
                generated_at=row["generated_at"],
            )
    except (KeyError, ValueError, TypeError, ValidationError) as exc:
        logger.warning("Could not fetch existing summary for %s: %s", video_id, exc)
        return None


def _save_summary(summary: SessionSummary) -> None:
    """
    Save a SessionSummary object to the database. If a summary for the same video_id already exists, it will be updated.
    
    Args:
        summary: The SessionSummary object to be saved to the database.
    """
    
    with get_session() as session:
        record = SessionSummaryModel(
            video_id=summary.video_id,
            body=summary.body,
            session_date=summary.session_date,
            summary=summary.summary,
            key_topics=summary.key_topics,
            deputies_mentioned=summary.deputies_mentioned,
            decisions_made=summary.decisions_made,
            generated_at=summary.generated_at,
        )
        session.merge(record)
        session.commit()
