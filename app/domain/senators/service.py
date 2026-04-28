"""
Module responsible for the service layer of the senators domain, orchestrating the scraping of senators 
data and its persistence in the PostgreSQL database.

Functions:
- run_senators_pipeline: Scrape senators, persist them and return (records, count).
"""

from app.domain.senators.repositories.postgres_repository import (
    save_senators_to_postgres,
)
from app.scrapers.senate import scrape_senators_data
from app.domain.senators.schemas import SenatorRecord


def run_senators_pipeline() -> tuple[list[SenatorRecord], int]:
    """
    Scrape senators, persist them and return (records, count).

    Returns:
        tuple[list[SenatorRecord], int]: A tuple containing a list of SenatorRecord instances
        and the count of new records inserted into the database.
    """
    records = scrape_senators_data()

    inserted_count = save_senators_to_postgres(records)
    return records, inserted_count
