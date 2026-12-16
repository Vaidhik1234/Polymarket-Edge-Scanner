import os
from unittest.mock import patch

import pytest
from sqlalchemy.orm import Session

from app.database import engine
from app.models import ScanCheckpoint
from app.sync import sync_page


@pytest.mark.skipif(os.getenv("RUN_SCHEMA_TESTS") != "1", reason="requires disposable PostgreSQL")
def test_resume_retry_manual_import_and_wrap():
    with patch("app.sync.active_events", side_effect=[[object()], [object()], [], []]) as fetch:
        with patch("app.sync.store_event"):
            sync_page(None, 1)
        with patch("app.sync.store_event", side_effect=ValueError("invalid market")):
            with pytest.raises(ValueError):
                sync_page(None, 1)
        sync_page(30, 1)
        sync_page(None, 1)
    assert [call.kwargs["offset"] for call in fetch.call_args_list] == [0, 1, 30, 1]
    with Session(engine()) as session, session.begin():
        checkpoint = session.get(ScanCheckpoint, "active_events")
        assert checkpoint.next_offset == 0
        session.delete(checkpoint)
