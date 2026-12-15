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
        # The guest didn't ask to hear about their own entries.
        self.assertNotIn(self.guest_id, recipients)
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
        sent = self.send(
            self.guest_event(user_id=self.resident_id, outcome="denied")
        )
        self.assertEqual([s[0] for s in sent], [self.resident_id])

    def test_apartment_admin_can_turn_guest_notifications_off(self):
        headers = {"X-API-Key": self.manager_key}
        response = self.client.get("/notification-preferences", headers=headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "own_access": False,
                "guest_access": True,
                "guest_access_available": True,
                "unmanaged_guest_access": False,
                "unmanaged_guest_access_available": False,
            },
        )

        response = self.client.put(
            "/notification-preferences", json={"guest_access": False}, headers=headers
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()["guest_access"])

        sent = self.send(self.guest_event())
        self.assertNotIn(self.manager_id, [s[0] for s in sent])


    def add_external_guest(self):
        with db.get_db() as session:
            apartment = db.Apartment(number="External", description="Service")
            session.add(apartment)
            session.flush()
            guest = db.User(
                name="Waste collection",
                role="guest",
                apartment_id=apartment.id,
                is_active=True,
            )
            session.add(guest)
            session.commit()
            return guest.id

    def test_building_admins_opt_in_to_guests_of_apartments_without_admin(self):
        external_guest_id = self.add_external_guest()
        admin_key = "admin-key-for-tests-ffff"
        store_key(admin_key, self.admin_id, "full")
        headers = {"X-API-Key": admin_key}

        # Off by default: nobody hears about the external guest.
        sent = self.send(self.guest_event(user_id=external_guest_id))
        self.assertEqual(sent, [])

        response = self.client.get("/notification-preferences", headers=headers)
        self.assertFalse(response.json()["unmanaged_guest_access"])
        self.assertTrue(response.json()["unmanaged_guest_access_available"])

        response = self.client.put(
            "/notification-preferences",
            json={"unmanaged_guest_access": True},
            headers=headers,
        )
        self.assertEqual(response.status_code, 200)
        # Changing one setting leaves the other alone.
        self.assertTrue(response.json()["guest_access"])

        sent = self.send(self.guest_event(user_id=external_guest_id))
        admin = [s for s in sent if s[0] == self.admin_id]
        self.assertEqual(admin[0][2], "Waste collection opened the door with their PIN.")

        # An apartment with its own admin still goes only to that apartment.
        sent = self.send(self.guest_event())
        self.assertEqual(
            sorted(s[0] for s in sent),
            sorted([self.manager_id, self.admin_id]),
        )

    def test_apartment_admins_cannot_follow_other_apartments(self):
        response = self.client.put(
            "/notification-preferences",
            json={"unmanaged_guest_access": True},
            headers={"X-API-Key": self.manager_key},
        )
        self.assertEqual(response.status_code, 403)


    def test_own_entries_are_opt_in_but_denied_attempts_always_notify(self):
        resident_key = "resident-key-for-tests-gggg"
        store_key(resident_key, self.resident_id, "full")
        headers = {"X-API-Key": resident_key}
        own_event = self.guest_event(user_id=self.resident_id)

        self.assertEqual(self.send(own_event), [])
        denied = self.send(dict(own_event, outcome="denied", reason="inactive_user"))
        self.assertEqual([s[0] for s in denied], [self.resident_id])

        response = self.client.put(
            "/notification-preferences", json={"own_access": True}, headers=headers
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["own_access"])
        self.assertEqual([s[0] for s in self.send(own_event)], [self.resident_id])


if __name__ == "__main__":
    unittest.main()
