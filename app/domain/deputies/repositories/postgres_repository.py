"""
Module responsible for the PostgreSQL repository implementation for managing deputies data. 
It provides functions to initialize the database tables and save deputy records 
while avoiding duplicates based on specific criteria.

Functions:
- init_postgres_tables: Create the necessary tables in the PostgreSQL database if they don't already exist.
- save_deputies_to_postgres: Save a list of DeputyRecord instances to the PostgreSQL database, checking for duplicates 
    based on the combination of name, electoral district number and political party before inserting new records.
"""

import logging
from sqlalchemy.exc import SQLAlchemyError

from app.db.postgres import SessionLocal, engine
from app.domain.deputies.schemas import DeputyRecord
from app.models.postgres.base import Base
from app.models.postgres.deputy import Deputy

logger = logging.getLogger(__name__)


def init_postgres_tables() -> None:
    """
    Create the necessary tables in the PostgreSQL database if they don't already exist.
    """

    Base.metadata.create_all(bind=engine)


def save_deputies_to_postgres(records: list[DeputyRecord]) -> int:
    """
    Save a list of DeputyRecord instances to the PostgreSQL database. This function checks for
    duplicates based on the combination of name, electoral district number and political party
    before inserting new records.

    Args:
        records (list[DeputyRecord]): A list of DeputyRecord instances to be saved to the database.

    Returns:
        int: The number of new records that were inserted into the database.
    """

    init_postgres_tables()
    db = SessionLocal()
    inserted_count = 0

    try:
        for record in records:
            exists = (
                db.query(Deputy)
                .filter_by(
                    name=record.name,
                    district_number=record.electoral_district_number,
                    political_party=record.political_party,
                )
                .first()
            )

            if exists:
                continue

            db.add(
                Deputy(
                    name=record.name,
                    district_name=record.electoral_district_name,
                    district_number=record.electoral_district_number,
                    political_party=record.political_party,
                    scraped_at=record.scraped_at,
                )
            )
            inserted_count += 1

        db.commit()
        logger.info("Deputies saved: %d new record(s) inserted.", inserted_count)
        return inserted_count

    except SQLAlchemyError:
        db.rollback()
        logger.exception("Failed to save deputies to database.")
        raise
    finally:
        db.close()
