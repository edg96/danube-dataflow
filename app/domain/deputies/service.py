"""
Module responsible for the service layer of the deputies domain, orchestrating the scraping of deputies 
data and its persistence in the PostgreSQL database.

Functions:
- run_deputies_pipeline: Scrape deputies, persist them and return (records, count).
"""

from app.domain.deputies.repositories.postgres_repository import (
    save_deputies_to_postgres,
)
from app.scrapers.chamber_of_deputies import scrape_deputies_data
from app.domain.deputies.schemas import DeputyRecord


def run_deputies_pipeline() -> tuple[list[DeputyRecord], int]:
    """
    Scrape deputies, persist them and return (records, count).

    Returns:
        tuple[list[DeputyRecord], int]: A tuple containing a list of DeputyRecord instances
        and the count of new records inserted into the database.
    """
    records = scrape_deputies_data()

    inserted_count = save_deputies_to_postgres(records)
    return records, inserted_count
