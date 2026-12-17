import logging
import os
from datetime import datetime, timezone

from apscheduler.schedulers.blocking import BlockingScheduler

from sqlalchemy.orm import Session
from app.database import engine
from app.notifications import get_state, notify, now, deliver
from app.thresholds import poll as poll_thresholds
from app.providers import poll_x, poll_discord
from app.signals import deadlines, related_prices
from app.sync import sync_page
from app.feeds import poll as poll_feeds, poll_pages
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
    scheduler.add_job(scan, "interval", id="market-scan", seconds=interval, next_run_time=datetime.now(timezone.utc),
                      coalesce=True, max_instances=1)
    scheduler.add_job(poll_wallets, "interval", id="poll_wallets", seconds=interval, coalesce=True, max_instances=1)
    scheduler.add_job(poll_feeds, "interval", id="poll_feeds", seconds=interval, coalesce=True, max_instances=1)
    x_interval = max(60,int(os.getenv("X_POLL_SECONDS","900")))
    scheduler.add_job(poll_thresholds, "interval", id="poll_thresholds", seconds=interval, max_instances=1)
    scheduler.add_job(related_prices, "interval", id="related_prices", seconds=interval, max_instances=1)
    scheduler.add_job(poll_pages, "interval", id="poll_pages", seconds=interval, max_instances=1)
    scheduler.add_job(poll_x, "interval", id="poll_x", seconds=x_interval, max_instances=1)
    scheduler.add_job(poll_discord, "interval", id="poll_discord", seconds=60, max_instances=1)
    scheduler.add_job(deadlines, "interval", id="deadlines", seconds=interval, next_run_time=now(), max_instances=1)
    scheduler.add_job(deliver, "interval", id="deliver", seconds=5, max_instances=1)
    with Session(engine()) as db, db.begin():
        state = get_state(db, "worker-config")
        state.data = {"scan_seconds":interval, "batch_size":batch, "x_seconds":x_interval,
                      "x":bool(os.getenv("X_BEARER_TOKEN")), "discord":bool(os.getenv("DISCORD_BOT_TOKEN")),
                      "telegram":bool(os.getenv("TELEGRAM_BOT_TOKEN") and os.getenv("TELEGRAM_CHAT_ID")),
                      "x_budget":os.getenv("X_DAILY_BUDGET_USD","0")}
        state.updated_at = now()

    def failed(event):
        with Session(engine()) as db, db.begin():
            stamp = now()
            notify(db, f"failure:{event.job_id}:{stamp:%Y-%m-%d-%H}", f"Monitoring job {event.job_id} failed. Check worker logs.")

    from apscheduler.events import EVENT_JOB_ERROR
    scheduler.add_listener(failed, EVENT_JOB_ERROR)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    scheduler.start()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
