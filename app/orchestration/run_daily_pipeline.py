"""
Module responsible for orchestrating the daily pipeline that runs the following tasks in sequence:
1. Scrape deputies and senators data, persist it to the database and log the number of new records inserted.
2. Run the YouTube pipeline to generate summaries of parliamentary sessions.
3. Send a daily report email containing the scraped data and generated summaries.

Functions:
- run_all_systems: Main function to run all pipelines in sequence and send the daily report email, while logging the progress and execution time.
"""

import logging
from datetime import datetime, timezone

from app.domain.deputies.service import run_deputies_pipeline
from app.domain.senators.service import run_senators_pipeline
from app.notifications.email_sender import send_daily_report
from app.youtube.pipeline import run_youtube_pipeline

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


def run_all_systems() -> None:
    """
    Run all pipelines in sequence and send the daily report email.
    """

    start = datetime.now(timezone.utc)
    logger.info("⚙️ Daily pipeline started at %s UTC ⚙️", start.isoformat())

    # 1. Scrape deputies and senators
    logger.info("⏩ Step 1/3: Scraping parliamentary members...")
    deputies, deputy_count = run_deputies_pipeline()
    senators, senator_count = run_senators_pipeline()
    logger.info(
        "✅ Politicians scrapping pipeline completed. Number of new records inserted: deputies %d | senators = %d",
        deputy_count,
        senator_count,
    )

    # 2. YouTube pipeline
    logger.info("⏩ Step 2/3: Running YouTube session pipeline...")
    summaries = run_youtube_pipeline()
    logger.info(
        "✅ YouTube pipeline complete — %d summary/summaries generated",
        len(summaries),
    )

    # 3. Email report
    if not summaries:
        logger.warning("⚠️ No summaries were generated — skipping email report.")
        elapsed = (datetime.now(timezone.utc) - start).total_seconds()
        logger.info("🏁 Daily pipeline finished in %.1f seconds 🏁", elapsed)
        return
    
    logger.info("⏩ Step 3/3: Sending email report...")
    send_daily_report(deputies, senators, summaries)
    logger.info("✅ Sending email pipeline completed")

    elapsed = (datetime.now(timezone.utc) - start).total_seconds()
    logger.info("🏁 Daily pipeline finished in %.1f seconds 🏁", elapsed)


if __name__ == "__main__":
    run_all_systems()
