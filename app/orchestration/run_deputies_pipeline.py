"""
Modules responsible for orchestrating the execution of the deputies pipeline.
"""

import logging

from app.domain.deputies.service import run_deputies_pipeline

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


if __name__ == "__main__":
    processed_count = run_deputies_pipeline()
    logger.info("Deputies pipeline completed. Processed records: %s", processed_count)
