"""
Module responsible for defining the data models used in the YouTube scraping and summarization pipeline.
"""

from typing import Optional, Literal
from datetime import date, datetime, timezone
from pydantic import BaseModel, Field

SessionBody = Literal["chamber_of_deputies", "senate"]


class SessionVideo(BaseModel):
    """
    Represents a YouTube video of a parliamentary session, including metadata and extracted
    session date.

    Attributes:
        video_id: The unique identifier of the YouTube video.
        title: The title of the YouTube video.
        body: The parliamentary body that published the video.
        published_at: The datetime when the video was published on YouTube.
        description: The description of the YouTube video, if available.
        duration_seconds: The duration of the video in seconds, if available.
        thumbnail_url: The URL of the video's thumbnail image, if available.
        session_date: The date of the parliamentary session, if it can be extracted from the title
    """

    video_id: str
    title: str
    body: SessionBody
    published_at: datetime
    description: Optional[str] = None
    duration_seconds: Optional[int] = None
    thumbnail_url: Optional[str] = None
    session_date: date | None = None


class SessionSummary(BaseModel):
    """
    Represents a summary of a parliamentary session video, including key topics, speakers
    mentioned, and decisions made.

    Attributes:
        video_id: The unique identifier of the YouTube video.
        body: The parliamentary body that published the session.
        session_date: The date of the parliamentary session, if available.
        transcript_text: The full transcript text of the session, if available.
        summary: A concise summary of the session's content.
        key_topics: A list of key topics discussed during the session.
        deputies_mentioned: A list of participants mentioned during the session. The persisted
            field name is preserved for backwards compatibility.
        decisions_made: A list of decisions made during the session.
        generated_at: The timestamp when the summary was generated.
    """

    video_id: str
    body: SessionBody
    session_date: date | None = None
    transcript_text: Optional[str] = None
    summary: str
    key_topics: list[str] = Field(default_factory=list)
    deputies_mentioned: list[str] = Field(default_factory=list)
    decisions_made: list[str] = Field(default_factory=list)
    generated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
