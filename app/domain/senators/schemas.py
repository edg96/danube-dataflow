"""
Module responsible for defining the Pydantic schemas used in the senators domain.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class SenatorRecord(BaseModel):
    """
    Pydantic model representing a senator record.
    """

    # Value 3 was chosen based on the shortest name in the romanian cultural
    # context (e.g., "Ion", "Ana").
    name: str = Field(..., min_length=3)
    electoral_district_number: Optional[int] = None
    electoral_district_name: Optional[str] = None
    political_party: Optional[str] = None
    scraped_at: Optional[datetime] = None
