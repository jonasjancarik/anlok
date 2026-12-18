<!-- read_when: Deploying, verifying or restoring the Mělnická Raspberry Pi installation. -->

# Raspberry Pi deployment

SSH host: `rpi.melnicka7.cz` (user `pi`, through Cloudflare Access).

- Backend checkout: `/home/pi/anlok`, service directory `services/access-api`.
- Service: `door-api.service`, running as `pi` with `gpio` and `input` groups.
- Runtime: system Python 3.11 and the project's locked uv environment.
- Database: `/home/pi/door-pin/data.db`. Set
  `DATABASE_URL=sqlite:////home/pi/door-pin/data.db` in the service `.env`.
- Production settings: private `.env` in the service directory; never commit it.
- API: <https://door-api.melnicka7.cz> through the existing port 8000 tunnel route.
- Web: <https://unlock.melnicka7.cz>, Pages project `door-control-web-app`.

The API and SSH share a tunnel connector. An API deployment does not require
restarting cloudflared or Docker. Keep a person at the door with alternative
access during hardware changes. Application imports initialize GPIO; isolate
migration rehearsals with mocked hardware and a database snapshot.

## Updating

Commit and push intended changes, then pull the chosen revision into the Pi's
checkout. Run `uv sync --locked --python /usr/bin/python3` in the service
directory before interrupting the running API. Keep one API worker.

Take a consistent SQLite snapshot and preserve the old unit, environment and
source revision. Stop the API, take a final snapshot, then start the chosen
release. Never run first-time setup against the production database.

Build `apps/web` with explicit production URLs, overriding local development
settings. Upload a Pages preview before publishing the static `out` directory
to production. Automatic builds from the legacy standalone repository are
disabled; deployments are currently manual.

Verify public health, authentication, reader startup and physical PIN/RFID/app
unlocking, including relay deactivation. Check activity and configured push
delivery. `/health` alone does not verify the hardware.

Run `sudo systemctl start anlok-db-backup.service` and verify its result. The
existing nightly timer still backs up the same database path to private R2.

## Recovery

The initial deployment recovery directory is
`/home/pi/anlok-recovery/20261118T094802Z`. It contains the original service,
private environment, legacy Git bundle and pre-cutover database snapshots.
The original checkout and virtual environment remain at `/home/pi/door-pin`.

Stop the candidate before restoring the old unit or database. Preserve a copy
of the current database and account for writes since cutover. Restore a
snapshot only if required; validate database compatibility before retaining a
migrated database with older code. Reload systemd, start the old service, and
verify physical access. Restore the earlier Pages deployment separately if
needed. Previous Pages production deployment:
`3dc40837-b6f1-49ae-9660-53258f1386f9`.

## Initial release

Backend source revision: `13c92c31ad8c57d7684624f8b20f66f9ad5fe233`.
The isolated migration rehearsal used a database snapshot and mocked GPIO;
existing account and credential records were preserved. All 74 backend tests,
four web tests and five native-app tests passed. The web production build
passed compilation, lint and type checking.

The user confirmed existing PIN, RFID and native-app unlocking after the
switch. Logs show relay deactivation after 10 seconds for each test, and the
corresponding activity events were recorded. Live account and credential
records matched the final pre-cutover snapshot. The post-upgrade backup
completed successfully. Public health, OAuth discovery, unauthenticated access
denial and the production web sign-in screen were verified.

Web sign-in/unlocking and the complete browser OAuth consent flow remain
unverified. Physical startup behavior was not observed at the door; the user
plans to watch the next Pi boot. Boot enablement was checked without rebooting.
Pages production deployment: `4201284e-b3cd-492f-8601-c571ce075ac9`.

APNs and FCM delivery credentials remain absent from the Pi. Push delivery is
unconfigured and unverified; it requires separate configuration and testing.

## Anonymized activity log (2026-12-15)

Backend revision `7588a84` moved the Pi from `13c92c3`. The full activity log
is off, so new access events and the reader's text log no longer name people.
All 939 earlier events were anonymized with
`scripts/anonymize_activity_log.py` and the four notification delivery rows
were deleted; the database integrity check passed and a backup to R2
succeeded afterwards.

Snapshots taken before the update and before anonymizing are in
`/home/pi/anlok-recovery/20261215T172403Z-activity-log`, together with a copy
of `app.log`. They, the November recovery snapshots, older R2 backups and the
live `logs/app.log` still contain the earlier personal data. Door unlocking
after the update was not tested physically.

## Push notifications (2026-12-15)

Push is configured on the Pi. The keys live outside the checkout in
`/home/pi/anlok-secrets/` (directory `700`, files `600`):

- `AuthKey_7A4MWGR57B.p8`: APNs key "Anlok push", Team ID `2B4C6M3Y44`,
  Sandbox & Production, team scoped. Apple doesn't let you download it again;
  if it's lost, revoke it and create a new one.
- `fcm-service-account.json`: Firebase Admin SDK key for project
  `personal-302614` (`firebase-adminsdk-fbsvc@…`).

The `APNS_*` and `FCM_*` lines were appended to
`services/access-api/.env`; the previous file is saved as
`/home/pi/anlok-secrets/env.before-push`. Both credentials were checked to
load (FCM token refresh, APNs JWT signing) and `/health` returned ok after the
restart. At that point one Android device and no iPhone was registered.

## Guest notifications for apartment admins (2026-12-15)

Deployed `c0065dd` (from `7588a84`). The database was backed up first to
`/home/pi/anlok-recovery/20261215T2155Z-guest-notifications/data-before-pull.db`.
On start the migration added `users.notify_guest_access`, on for every user.
After the restart `/health` returned ok, `/notification-preferences` returned
401 without auth and `integrity_check` was ok. Push was confirmed on one
Android phone with a test sent directly through Firebase; a real guest entry
and an iPhone have not been tested.

## Building admins and guests without an apartment admin (2026-12-15)

Deployed `2bc5a0f`, backup in
`/home/pi/anlok-recovery/20261215T2215Z-unmanaged-guests/`. The migration added
`users.notify_unmanaged_guest_access`, off for all three building admins, so
guests of "External" (no apartment admin) still notify nobody until an admin
turns it on in a new app build or through `PUT /notification-preferences`.
`/health` and `integrity_check` were ok after the restart.

## Opt-in notifications about your own entries (2026-12-15)

Deployed `4acdf2e`, backup in `/home/pi/anlok-recovery/20261215T2240Z-own-access/`.
The migration added `users.notify_own_access`, off for everyone; it was turned on
by hand for user 9 (the only person with a registered phone), so their own
entries keep notifying them. Denied attempts always notify. `/health` and
`integrity_check` were ok after the restart.

## Names for single apartments and log search (2026-12-18)

Deployed `3b0b522`, backup in
`/home/pi/anlok-recovery/20261218T1400Z-apartment-log/data-before-pull.db`.
The migration added `apartments.full_activity_log`, off everywhere; it was then
turned on for apartment 13 ("External"), so entries by contractors and service
workers are recorded with names while the building-wide full log stays off.
`/health` and `integrity_check` were ok after the restart. A real entry from
External has not been checked yet.
