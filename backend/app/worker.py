import logging
import os
from datetime import datetime, timezone

from apscheduler.schedulers.blocking import BlockingScheduler

from app.sync import sync_page
from app.feeds import poll as poll_feeds
from app.wallet_watch import poll as poll_wallets

logger = logging.getLogger(__name__)


def main():
    interval = int(os.getenv("SCAN_INTERVAL_SECONDS", "300"))
    batch = int(os.getenv("SCAN_BATCH_SIZE", "10"))
    if interval < 10 or not 1 <= batch <= 100:
        raise ValueError("Scan interval must be >= 10 seconds and batch size between 1 and 100")

    def scan():
        count = sync_page(None, batch)
        logger.info("Imported %d events", count)

    scheduler = BlockingScheduler(timezone="UTC")
    scheduler.add_job(scan, "interval", seconds=interval, next_run_time=datetime.now(timezone.utc),
                      coalesce=True, max_instances=1)
    scheduler.add_job(poll_wallets, "interval", seconds=interval, coalesce=True, max_instances=1)
    scheduler.add_job(poll_feeds, "interval", seconds=interval, coalesce=True, max_instances=1)
    scheduler.start()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
