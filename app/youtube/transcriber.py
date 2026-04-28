"""
Module responsible for transcribing parliamentary session videos using the AssemblyAI API.

Functions:
- transcribe_video: Main function to transcribe a YouTube video by downloading its audio, uploading it to AssemblyAI, and requesting a transcript.
- _download_audio: Internal function to download the audio of a YouTube video using yt-dlp and return the path to the downloaded MP3 file.
- _upload_to_assemblyai: Internal function to upload the audio file to AssemblyAI and return the upload URL for transcription.
- _request_transcript: Internal function to request a transcript from AssemblyAI for the uploaded audio file and poll until the transcript is ready.
"""

import logging
import time
from typing import Any, Optional
from pathlib import Path

import requests

from app.config import settings
from app.constants.urls import ASSEMBLYAI_TRANSCRIPT_URL, ASSEMBLYAI_UPLOAD_URL

try:
    import yt_dlp
except ImportError as exc:
    raise RuntimeError(
        "yt-dlp is not installed. Run: pip install yt-dlp"
    ) from exc

logger = logging.getLogger(__name__)


def transcribe_video(video_id: str) -> Optional[str]:
    """
    Transcribe a YouTube video by downloading its audio, uploading it to AssemblyAI, and requesting a transcript.
    
    Args:
        video_id: The YouTube video ID to be transcribed.
    
    Returns:
        The transcribed text if successful, or None if any step fails.
    """

    audio_path = _download_audio(video_id)
    if not audio_path:
        return None

    try:
        upload_url = _upload_to_assemblyai(audio_path)
        if not upload_url:
            return None
        return _request_transcript(upload_url)
    finally:
        if audio_path.exists():
            audio_path.unlink()
            logger.info("Cleaned up local audio file: %s", audio_path)


def _download_audio(video_id: str) -> Optional[Path]:
    """
    Download the audio of a YouTube video using yt-dlp and return the path to the downloaded MP3 file.
    
    Args:
        video_id: The YouTube video ID to download.
    
    Returns:
        The Path to the downloaded MP3 file if successful, or None if the download fails.
    """
    
    logger.info("Downloading audio for video %s...", video_id)

    output_dir = Path("tmp_audio")
    output_dir.mkdir(parents=True, exist_ok=True)

    output_base = output_dir / video_id
    final_mp3 = output_base.with_suffix(".mp3")

    ydl_opts: dict[str, Any] = {
        "format": "bestaudio/best",
        "outtmpl": str(output_base) + ".%(ext)s",
        "noplaylist": True,
        "quiet": False,
        "no_warnings": False,
        "extractor_args": {
            "youtube": {
                "player_client": ["web"],
            }
        },
        "js_runtimes": {"node": {}},
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }
        ],
        "cookiefile": "cookies.txt",
    }

    try:
        url = f"https://www.youtube.com/watch?v={video_id}"
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:  # type: ignore[attr-defined]
            ydl.download([url])

        if final_mp3.exists():
            size_mb = final_mp3.stat().st_size / (1024 * 1024)
            logger.info("Audio downloaded: %s (%.1f MB)", final_mp3, size_mb)
            return final_mp3

        logger.error("yt-dlp finished but MP3 file was not created: %s", final_mp3)
        return None

    except Exception as exc:
        logger.error(
            "Video unavailable or download blocked for %s: %s",
            video_id,
            exc,
        )
        return None


def _upload_to_assemblyai(audio_path: Path) -> Optional[str]:
    """
    Upload the audio file to AssemblyAI and return the upload URL for transcription.
    
    Args:
        audio_path: The Path to the local audio file to be uploaded.
    
    Returns:
        The upload URL returned by AssemblyAI if the upload is successful, or None if the upload fails.
    """
    
    logger.info("Uploading audio to AssemblyAI...")

    headers = {"authorization": settings.assemblyai_api_key}

    try:
        with audio_path.open("rb") as f:
            response = requests.post(
                ASSEMBLYAI_UPLOAD_URL,
                headers=headers,
                data=f,
                timeout=300,
            )
        response.raise_for_status()

        upload_url = response.json().get("upload_url")
        if not upload_url:
            logger.error("AssemblyAI upload response missing upload_url.")
            return None

        logger.info("Audio uploaded successfully.")
        return str(upload_url)

    except requests.RequestException as exc:
        logger.error("Failed to upload audio to AssemblyAI: %s", exc)
        return None


def _request_transcript(upload_url: str) -> Optional[str]:
    """
    Request a transcript from AssemblyAI for the uploaded audio file and poll until the transcript is ready.
    
    Args:
        upload_url: The URL of the uploaded audio file returned by AssemblyAI.
    
    Returns:
        The transcribed text if the transcription is successful, or None if the transcription fails or times out.
    """
    
    logger.info("Submitting transcription job to AssemblyAI (language: Romanian)...")

    headers = {
        "authorization": settings.assemblyai_api_key,
        "content-type": "application/json",
    }

    payload: dict[str, Any] = {
        "audio_url": upload_url,
        "speech_models": ["universal-3-pro", "universal-2"],
        "language_detection": True,
    }

    try:
        response = requests.post(
            ASSEMBLYAI_TRANSCRIPT_URL,
            json=payload,
            headers=headers,
            timeout=60,
        )
        logger.info("AssemblyAI response: %s", response.status_code)
        response.raise_for_status()

        transcript_id = response.json().get("id")
        if not transcript_id:
            logger.error("AssemblyAI transcript response missing id.")
            return None

        logger.info(
            "Transcription job submitted (id: %s). Polling for completion...",
            transcript_id,
        )

        polling_endpoint = f"{ASSEMBLYAI_TRANSCRIPT_URL}/{transcript_id}"

        for attempt in range(60):
            poll_response = requests.get(
                polling_endpoint,
                headers={"authorization": settings.assemblyai_api_key},
                timeout=60,
            )
            poll_response.raise_for_status()
            result = poll_response.json()

            status = result.get("status")
            if status == "completed":
                logger.info("Transcription complete after %d polls.", attempt + 1)
                return result.get("text")
            if status == "error":
                logger.error("AssemblyAI transcription failed: %s", result.get("error"))
                return None

            time.sleep(12)

        logger.error("AssemblyAI transcription timed out.")
        return None

    except requests.RequestException as exc:
        logger.error("Failed to request/poll AssemblyAI transcript: %s", exc)
        return None