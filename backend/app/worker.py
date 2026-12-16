import logging
import os
from datetime import datetime, timezone

from apscheduler.schedulers.blocking import BlockingScheduler

from app.sync import sync_page

logger = logging.getLogger(__name__)


def main():
    offset = 0
    interval = int(os.getenv("SCAN_INTERVAL_SECONDS", "300"))
    batch = int(os.getenv("SCAN_BATCH_SIZE", "10"))
    if interval < 10 or not 1 <= batch <= 100:
        raise ValueError("Scan interval must be >= 10 seconds and batch size between 1 and 100")

    def scan():
        nonlocal offset
        count = sync_page(offset, batch)
        logger.info("Imported page at offset %d with %d events", offset, count)
        offset = offset + count if count == batch else 0

    scheduler = BlockingScheduler(timezone="UTC")
    scheduler.add_job(scan, "interval", seconds=interval, next_run_time=datetime.now(timezone.utc),
                      coalesce=True, max_instances=1)
    scheduler.start()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
