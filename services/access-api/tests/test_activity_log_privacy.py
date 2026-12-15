import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

import api
import src.access_events as access_events
import src.activity_log_settings as activity_log_settings
import src.db as db
from tests.test_api_key_scope_regressions import store_key
from tests.test_oauth_mcp import DatabaseTestMixin


class ActivityLogPrivacyTests(DatabaseTestMixin, unittest.TestCase):
    def setUp(self):
        super().setUp()
        activity_log_settings._clear_cache()
        self.admin_id = self.user_ids["admin@example.com"]
        self.resident_id = self.user_ids["resident1@example.com"]
        self.admin_key = "admin-key-for-tests-cccc"
        self.resident_key = "resident-key-for-tests-dddd"
        store_key(self.admin_key, self.admin_id, "full")
        store_key(self.resident_key, self.resident_id, "full")
        self.client = TestClient(api.app)

    def tearDown(self):
        activity_log_settings._clear_cache()
        super().tearDown()

    def record_shared_pin_event(self):
        with patch.object(access_events, "_dispatch_notifications") as dispatch:
            event = access_events.record_access_event(
                method="pin",
                outcome="granted",
                user_id=self.resident_id,
                credential_id=7,
                credential_label="Front door PIN",
                apartment_id=1,
                source="reader",
                metadata={
                    "shared_pin_match": True,
                    "matched_credentials": [
                        {"user_id": self.resident_id, "user_name": "Resident One"},
                        {"user_id": self.admin_id, "user_name": "Admin"},
                    ],
                    "matched_user_ids": [self.resident_id, self.admin_id],
                },
            )
        return event, dispatch

    def test_full_log_is_off_by_default(self):
        self.assertFalse(activity_log_settings.is_full_activity_log_enabled())
        response = self.client.get(
            "/settings/activity-log", headers={"X-API-Key": self.resident_key}
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()["full_log_enabled"])

    def test_events_are_stored_without_personal_data_by_default(self):
        event, dispatch = self.record_shared_pin_event()

        self.assertTrue(event["is_anonymized"])
        for field in (
            "user_id",
            "user_name",
            "actor_user_id",
            "credential_id",
            "credential_label",
            "apartment_id",
        ):
            self.assertIsNone(event[field], field)
        self.assertEqual(
            event["metadata"],
            {"shared_pin_match": True, "matched_credentials_count": 2},
        )
        with db.get_db() as session:
            stored = session.query(db.AccessEvent).one()
            self.assertNotIn("Resident One", stored.metadata_json)

        # The owner is still notified, but no delivery rows tie them to the event.
        dispatch.assert_called_once()
        notified_event = dispatch.call_args.args[1]
        self.assertEqual(notified_event["user_id"], self.resident_id)
        self.assertFalse(dispatch.call_args.kwargs["record_deliveries"])

    def test_only_admins_can_turn_on_the_full_log(self):
        response = self.client.put(
            "/settings/activity-log",
            json={"full_log_enabled": True},
            headers={"X-API-Key": self.resident_key},
        )
        self.assertEqual(response.status_code, 403)

        response = self.client.put(
            "/settings/activity-log",
            json={"full_log_enabled": True},
            headers={"X-API-Key": self.admin_key},
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["full_log_enabled"])

        event, dispatch = self.record_shared_pin_event()
        self.assertFalse(event["is_anonymized"])
        self.assertEqual(event["user_id"], self.resident_id)
        self.assertEqual(event["credential_label"], "Front door PIN")
        self.assertTrue(dispatch.call_args.kwargs["record_deliveries"])

    def test_text_log_does_not_name_people_while_anonymized(self):
        user = db.get_user(self.resident_id)
        self.assertEqual(activity_log_settings.user_for_log(user), "user")

        activity_log_settings.set_full_activity_log_enabled(True, self.admin_id)
        self.assertIn("Resident One", activity_log_settings.user_for_log(user))


if __name__ == "__main__":
    unittest.main()
