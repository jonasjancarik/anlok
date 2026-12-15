import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

import api
import src.access_event_store as access_event_store
import src.db as db
import src.notifications as notifications
from tests.test_api_key_scope_regressions import store_key
from tests.test_oauth_mcp import DatabaseTestMixin


class GuestAccessNotificationTests(DatabaseTestMixin, unittest.TestCase):
    def setUp(self):
        super().setUp()
        with db.get_db() as session:
            guest = db.User(
                name="Eva (cleaning)",
                role="guest",
                apartment_id=1,
                is_active=True,
            )
            session.add(guest)
            session.commit()
            self.guest_id = guest.id
        self.manager_id = self.user_ids["manager@example.com"]
        self.admin_id = self.user_ids["admin@example.com"]
        self.resident_id = self.user_ids["resident1@example.com"]
        self.manager_key = "manager-key-for-tests-eeee"
        store_key(self.manager_key, self.manager_id, "full")
        self.client = TestClient(api.app)

    def send(self, event):
        sent = []

        def devices(user_id):
            return [{"id": user_id, "provider": "apns", "push_token": f"t{user_id}"}]

        def deliver(device, title, body, data):
            sent.append((device["id"], title, body, data["type"]))
            return notifications.ProviderResult(status="sent")

        with patch.object(
            access_event_store, "get_active_notification_devices", devices
        ), patch.object(notifications, "_send_device_notification", deliver):
            notifications.send_access_event_notifications(
                1, event=event, record_deliveries=False
            )
        return sent

    def guest_event(self, **overrides):
        event = {
            "method": "pin",
            "outcome": "granted",
            "user_id": self.guest_id,
            "credential_label": "Cleaning PIN",
            "reason": None,
            "metadata": {},
        }
        event.update(overrides)
        return event

    def test_apartment_admins_hear_when_a_guest_opens_the_door(self):
        sent = self.send(self.guest_event())

        recipients = {user_id: body for user_id, _, body, _ in sent}
        self.assertIn(self.guest_id, recipients)
        self.assertEqual(
            recipients[self.manager_id], "Eva (cleaning) opened the door with their PIN."
        )
        # The building admin lives in the same apartment, so they hear too.
        self.assertIn(self.admin_id, recipients)
        self.assertNotIn(self.resident_id, recipients)

    def test_denied_guest_attempts_explain_why(self):
        sent = self.send(
            self.guest_event(outcome="denied", reason="outside_allowed_schedule")
        )
        manager = [s for s in sent if s[0] == self.manager_id]
        self.assertEqual(manager[0][1], "Your guest couldn't get in")
        self.assertIn("outside the times you allowed", manager[0][2])
        self.assertEqual(manager[0][3], "guest_access_event")

    def test_residents_do_not_notify_apartment_admins(self):
        sent = self.send(self.guest_event(user_id=self.resident_id))
        self.assertEqual([s[0] for s in sent], [self.resident_id])

    def test_apartment_admin_can_turn_guest_notifications_off(self):
        headers = {"X-API-Key": self.manager_key}
        response = self.client.get("/notification-preferences", headers=headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(), {"guest_access": True, "guest_access_available": True}
        )

        response = self.client.put(
            "/notification-preferences", json={"guest_access": False}, headers=headers
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()["guest_access"])

        sent = self.send(self.guest_event())
        self.assertNotIn(self.manager_id, [s[0] for s in sent])


if __name__ == "__main__":
    unittest.main()
