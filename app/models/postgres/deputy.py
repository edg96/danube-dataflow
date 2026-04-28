"""
Database persistence module for deputies.

This module defines the SQLAlchemy ORM model for the `deputies` table
and provides utilities to initialize the database schema and persist
scraped deputy data into a PostgreSQL database.

The data source is the result of the function scrape_deputies_data() from
the scrapers package.
"""

from sqlalchemy import Column, DateTime, Integer, String, UniqueConstraint
from app.models.postgres.base import Base


class Deputy(Base):
    """
    SQLAlchemy ORM model representing a deputy.

    Attributes:
        id (int): Primary key.
        name (str): Full name of the deputy.
        district_name (str): Name of the electoral district.
        district_number (int): Electoral district number.
        political_party (str): Political party affiliation.
        scraped_at (datetime): When this record was scraped.
    """

    __tablename__ = "deputies"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, nullable=False)
    district_name = Column(String, nullable=True)
    district_number = Column(Integer, nullable=True)
    political_party = Column(String, nullable=True)
    scraped_at = Column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        UniqueConstraint(
            "name",
            "district_name",
            "political_party",
            name="uq_deputy_name_district_party",
        ),
    )
