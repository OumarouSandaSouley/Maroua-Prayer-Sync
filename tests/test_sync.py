"""Tests hors ligne de la configuration, des dates et de la synchronisation."""

import os
import unittest
from datetime import date, datetime
from unittest.mock import MagicMock, patch

from googleapiclient.errors import HttpError
from httplib2 import Response

from prayer_sync.aladhan import AlAdhanClient
from prayer_sync.__main__ import http_error_reason
from prayer_sync.calendar import SOURCE, event_body, sync_event
from prayer_sync.config import Config, PRAYERS, ZONE
from prayer_sync.dates import monday_of_week


class SyncTests(unittest.TestCase):
    def test_monday_of_week(self):
        self.assertEqual(monday_of_week(date(2026, 12, 28)), date(2026, 12, 28))
        self.assertEqual(monday_of_week(date(2027, 1, 3)), date(2026, 12, 28))
        self.assertEqual(monday_of_week(date(2027, 1, 4)), date(2027, 1, 4))

    def test_http_error_reason(self):
        self.assertEqual(http_error_reason(b'{"error":{"errors":[{"reason":"quotaExceeded"}]}}'), "quotaExceeded")
        self.assertEqual(http_error_reason(b'{"error":{"errors":[{"reason":"unexpected text"}]}}'), "indisponible")
        self.assertEqual(http_error_reason(b"invalid"), "indisponible")

    def test_configuration(self):
        with patch.dict(os.environ, {"PRAYER_DURATION_MINUTES": "20", "PRAYER_OFFSETS_JSON": '{"Fajr": -3}'}, clear=True):
            config = Config.from_env()
        self.assertEqual(config.duration_minutes, 20)
        self.assertEqual(config.offsets["Fajr"], -3)
        self.assertEqual(config.offsets["Isha"], 0)
        with patch.dict(os.environ, {"PRAYER_OFFSETS_JSON": '{"Fajr": true}'}, clear=True):
            with self.assertRaises(ValueError):
                Config.from_env()

    def test_times_and_offsets(self):
        client = AlAdhanClient()
        response = MagicMock()
        response.json.return_value = {"code": 200, "data": {
            "date": {"gregorian": {"date": "01-01-2027"}},
            "timings": dict.fromkeys(PRAYERS, "05:00 (WAT)")}}
        config = Config(15, {**dict.fromkeys(PRAYERS, 0), "Fajr": -5})
        try:
            with patch.object(client.session, "get", return_value=response):
                events = client.events_for_day(date(2027, 1, 1), config)
        finally:
            client.close()
        self.assertEqual(len(events), 5)
        self.assertEqual(events[0][1].strftime("%H:%M"), "04:55")
        self.assertEqual((events[0][2] - events[0][1]).total_seconds(), 900)
        self.assertEqual(events[0][1].tzinfo, ZONE)

    def test_id_stable_when_time_changes(self):
        day = date(2027, 1, 1)
        start = datetime(2027, 1, 1, 5, tzinfo=ZONE)
        later = datetime(2027, 1, 1, 6, tzinfo=ZONE)
        self.assertEqual(event_body(day, "Fajr", start, start)["id"], event_body(day, "Fajr", later, later)["id"])
        self.assertNotEqual(event_body(day, "Fajr", start, start)["id"], event_body(day, "Asr", start, start)["id"])

    def test_conflict_updates_only_owned_events(self):
        service = MagicMock()
        events = service.events.return_value
        events.insert.return_value.execute.side_effect = HttpError(Response({"status": "409"}), b"conflict")
        events.get.return_value.execute.return_value = {"extendedProperties": {"private": {"source": SOURCE}}}
        body = {"id": "abcde", "summary": "Fajr"}
        self.assertEqual(sync_event(service, "calendar", body), "mis à jour")
        events.patch.assert_called_once()
        events.get.return_value.execute.return_value = {}
        with self.assertRaises(ValueError):
            sync_event(service, "calendar", body)


if __name__ == "__main__":
    unittest.main()
