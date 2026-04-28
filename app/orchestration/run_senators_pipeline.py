"""
Modules responsible for orchestrating the execution of the senators pipeline.
"""

import logging

from app.domain.senators.service import run_senators_pipeline

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


if __name__ == "__main__":
    processed_count = run_senators_pipeline()
    logger.info("Senators pipeline completed. Processed records: %s", processed_count)
