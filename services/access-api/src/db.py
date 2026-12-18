import os
import datetime
import time
from src.logger import logger
from sqlalchemy import (
    create_engine,
    Column,
    Integer,
    String,
    ForeignKey,
    DateTime,
    Date,
    Time,
    Boolean,
    Text,
    func,
    inspect,
    text,
)
from sqlalchemy.orm import declarative_base, sessionmaker, relationship, joinedload
from contextlib import contextmanager
import src.utils as utils
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./data.db")

engine = create_engine(DATABASE_URL, echo=False)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


@contextmanager
def get_db():
    db = SessionLocal()
    try:
        yield db
    except Exception as e:
        logger.error(f"Database error: {e}")
        raise
    finally:
        db.close()


def add_getitem(cls):
    def __getitem__(self, key):
        return getattr(self, key)

    cls.__getitem__ = __getitem__
    return cls


@add_getitem
class Apartment(Base):
    __tablename__ = "apartments"
    id = Column(Integer, primary_key=True, index=True)
    number = Column(
        String, unique=True, nullable=False
    )  # todo: rename to "name", it's a string and we should have the flexibility to use any name, not just numbers
    description = Column(String)
    # Building admins can keep a named activity log for one apartment, such
    # as the one for contractors, while the rest of the log stays anonymous.
    full_activity_log = Column(
        Boolean, nullable=False, default=False, server_default="0"
    )
    users = relationship("User", back_populates="apartment", lazy="joined")


@add_getitem
class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
    email = Column(String, unique=True, nullable=True)
    role = Column(
        String, default="apartment_admin"
    )  # Can be 'apartment_admin', 'admin', 'user', or 'guest'
    creator_id = Column(String)
    apartment_id = Column(Integer, ForeignKey("apartments.id"))
    is_active = Column(Boolean, nullable=False, default=True)
    # Apartment admins hear about their guests' door use unless they turn it off.
    notify_guest_access = Column(
        Boolean, nullable=False, default=True, server_default="1"
    )
    # Everyone can opt in to hearing about their own successful entries;
    # denied attempts with their credentials are always sent.
    notify_own_access = Column(
        Boolean, nullable=False, default=False, server_default="0"
    )
    # Building admins can opt in to guests of apartments that have no admin.
    notify_unmanaged_guest_access = Column(
        Boolean, nullable=False, default=False, server_default="0"
    )
    apartment = relationship("Apartment", back_populates="users", lazy="joined")
    pins = relationship("Pin", back_populates="user")
    rfids = relationship("Rfid", back_populates="user", foreign_keys="[Rfid.user_id]")
    tokens = relationship("Token", back_populates="user")
    login_codes = relationship("LoginCode", back_populates="user")
    recurring_schedule = relationship("RecurringSchedule", back_populates="user")
    one_time_access = relationship("OneTimeAccess", back_populates="user")
    api_keys = relationship("APIKey", back_populates="user")
    notification_devices = relationship("NotificationDevice", back_populates="user")


@add_getitem
class Rfid(Base):
    __tablename__ = "rfids"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    hashed_uuid = Column(String, nullable=False)
    salt = Column(String, nullable=False)
    last_four_digits = Column(String(4), nullable=False)
    label = Column(String)
    created_at = Column(
        DateTime, default=datetime.datetime.utcnow
    )  # utcnow is deprecated in newer versions, but this will be likely run on an older version of python
    user = relationship(
        "User", back_populates="rfids", foreign_keys=[user_id], lazy="joined"
    )


@add_getitem
class Pin(Base):
    __tablename__ = "pins"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    hashed_pin = Column(String, nullable=False)
    salt = Column(String, nullable=False)
    label = Column(String)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    user = relationship("User", back_populates="pins", lazy="joined")


@add_getitem
class Token(Base):
    __tablename__ = "tokens"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    token_hash = Column(String, nullable=False)
    expiration = Column(Integer, nullable=False)
    user = relationship("User", back_populates="tokens", lazy="joined")


@add_getitem
class LoginCode(Base):
    __tablename__ = "login_codes"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    code_hash = Column(String, nullable=False)
    expiration = Column(Integer, nullable=False)
    user = relationship("User", back_populates="login_codes", lazy="joined")


@add_getitem
class RecurringSchedule(Base):
    __tablename__ = "recurring_schedules"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    day_of_week = Column(Integer)  # 0 for Monday, 6 for Sunday
    start_time = Column(Time, nullable=False)
    end_time = Column(Time, nullable=False)
    user = relationship("User", back_populates="recurring_schedule")


@add_getitem
class OneTimeAccess(Base):
    __tablename__ = "one_time_accesses"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    start_time = Column(Time, nullable=False)
    end_time = Column(Time, nullable=False)
    user = relationship("User", back_populates="one_time_access")


class APIKey(Base):
    __tablename__ = "api_keys"

    key_suffix = Column(String(4), primary_key=True)
    key_hash = Column(String(64), nullable=False)
    description = Column(String(200))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    is_active = Column(Boolean, default=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    # "full" keys act as their owner; "unlock" keys can only open the door.
    scope = Column(String, nullable=False, default="full", server_default="full")

    user = relationship("User", back_populates="api_keys")


class AccessEvent(Base):
    __tablename__ = "access_events"

    id = Column(Integer, primary_key=True, index=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow, index=True)
    method = Column(String, nullable=False, index=True)
    outcome = Column(String, nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    actor_user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    credential_id = Column(Integer, nullable=True)
    credential_label = Column(String, nullable=True)
    apartment_id = Column(
        Integer, ForeignKey("apartments.id"), nullable=True, index=True
    )
    reason = Column(String, nullable=True)
    source = Column(String, nullable=True)
    metadata_json = Column(Text, nullable=True)
    # True when the event was stored without the person, credential and
    # apartment because the full activity log was turned off.
    is_anonymized = Column(
        Boolean, nullable=False, default=False, server_default="0"
    )

    user = relationship("User", foreign_keys=[user_id], lazy="joined")
    actor_user = relationship("User", foreign_keys=[actor_user_id], lazy="joined")
    apartment = relationship("Apartment", lazy="joined")


class ServerSetting(Base):
    """Building-wide settings that administrators change from the apps."""

    __tablename__ = "server_settings"

    key = Column(String, primary_key=True)
    value = Column(Text, nullable=True)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)


class NotificationDevice(Base):
    __tablename__ = "notification_devices"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    push_token = Column(String, unique=True, nullable=False, index=True)
    legacy_expo_push_token = Column(
        "expo_push_token", String, unique=True, nullable=True
    )
    provider = Column(String, nullable=False, index=True)
    platform = Column(String, nullable=True)
    environment = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow)
    last_registered_at = Column(DateTime, default=datetime.datetime.utcnow)
    is_active = Column(Boolean, nullable=False, default=True)

    user = relationship("User", back_populates="notification_devices")


class NotificationDelivery(Base):
    __tablename__ = "notification_deliveries"

    id = Column(Integer, primary_key=True, index=True)
    access_event_id = Column(
        Integer, ForeignKey("access_events.id"), nullable=False, index=True
    )
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    notification_device_id = Column(
        Integer, ForeignKey("notification_devices.id"), nullable=False
    )
    status = Column(String, nullable=False, default="queued", index=True)
    provider_message_id = Column(String, nullable=True)
    error = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow)

    access_event = relationship("AccessEvent", lazy="joined")
    user = relationship("User", lazy="joined")
    notification_device = relationship("NotificationDevice", lazy="joined")


def _column_exists(table_name, column_name):
    inspector = inspect(engine)
    return any(
        column["name"] == column_name for column in inspector.get_columns(table_name)
    )


def _add_column_if_missing(table_name, column_name, definition):
    if _column_exists(table_name, column_name):
        return
    with engine.begin() as connection:
        connection.execute(text(f"ALTER TABLE {table_name} ADD COLUMN {definition}"))
    logger.info("Added missing database column %s.%s", table_name, column_name)


def _create_index_if_missing(index_name, table_name, columns, unique=False):
    unique_sql = "UNIQUE " if unique else ""
    with engine.begin() as connection:
        connection.execute(
            text(
                f"CREATE {unique_sql}INDEX IF NOT EXISTS {index_name} "
                f"ON {table_name} ({columns})"
            )
        )


def migrate_notification_schema():
    if engine.dialect.name != "sqlite":
        return

    _add_column_if_missing(
        "notification_devices",
        "push_token",
        "push_token VARCHAR",
    )
    _add_column_if_missing(
        "notification_devices",
        "provider",
        "provider VARCHAR",
    )
    _add_column_if_missing(
        "notification_devices",
        "environment",
        "environment VARCHAR",
    )
    _add_column_if_missing(
        "notification_deliveries",
        "provider_message_id",
        "provider_message_id VARCHAR",
    )
    _create_index_if_missing(
        "ix_notification_devices_push_token",
        "notification_devices",
        "push_token",
        unique=True,
    )
    _create_index_if_missing(
        "ix_notification_devices_provider",
        "notification_devices",
        "provider",
    )


def migrate_api_key_schema():
    if engine.dialect.name != "sqlite":
        return

    _add_column_if_missing(
        "api_keys",
        "scope",
        "scope VARCHAR NOT NULL DEFAULT 'full'",
    )


def migrate_access_event_schema():
    if engine.dialect.name != "sqlite":
        return

    _add_column_if_missing(
        "access_events",
        "is_anonymized",
        "is_anonymized BOOLEAN NOT NULL DEFAULT 0",
    )


def migrate_apartment_schema():
    if engine.dialect.name != "sqlite":
        return

    _add_column_if_missing(
        "apartments",
        "full_activity_log",
        "full_activity_log BOOLEAN NOT NULL DEFAULT 0",
    )


def migrate_user_schema():
    if engine.dialect.name != "sqlite":
        return

    _add_column_if_missing(
        "users",
        "notify_guest_access",
        "notify_guest_access BOOLEAN NOT NULL DEFAULT 1",
    )
    _add_column_if_missing(
        "users",
        "notify_unmanaged_guest_access",
        "notify_unmanaged_guest_access BOOLEAN NOT NULL DEFAULT 0",
    )
    _add_column_if_missing(
        "users",
        "notify_own_access",
        "notify_own_access BOOLEAN NOT NULL DEFAULT 0",
    )


def init_db():
    import src.oauth_models  # noqa: F401 - registers OAuth tables on Base.metadata

    Base.metadata.create_all(bind=engine)
    migrate_notification_schema()
    migrate_api_key_schema()
    migrate_access_event_schema()
    migrate_apartment_schema()
    migrate_user_schema()


def add_apartment(number, description=None):
    with get_db() as db:
        new_apartment = Apartment(number=number, description=description)
        db.add(new_apartment)
        db.commit()
        db.refresh(new_apartment)
        logger.info(f"Apartment {number} added with ID {new_apartment.id}")
        return new_apartment


def add_user(user):
    with get_db() as db:
        new_user = User(
            name=user.get("name"),
            email=user.get("email"),
            role=user.get("role", "apartment_admin"),
            creator_id=user.get("creator_id"),
            apartment_id=user.get("apartment_id"),
        )
        db.add(new_user)
        db.commit()
        db.refresh(new_user)

        logger.info(f"User {new_user.email} added with ID {new_user.id}")

        return new_user


def get_user(identifier):
    with get_db() as db:
        user = None
        if isinstance(identifier, int):
            user = db.query(User).filter(User.id == identifier).first()
        elif isinstance(identifier, str):
            user = db.query(User).filter(User.email == identifier).first()
        return user


def get_apartment_by_number(number):
    with get_db() as db:
        return db.query(Apartment).filter(Apartment.number == number).first()


def get_apartment_users(apartment_id):
    with get_db() as db:
        apartment = (
            db.query(Apartment)
            .options(joinedload(Apartment.users).joinedload(User.apartment))
            .filter(Apartment.id == apartment_id)
            .first()
        )
        if apartment:
            return apartment.users
        return []


def save_user(user):
    with get_db() as db:
        existing_user = db.query(User).filter(User.email == user["email"]).first()
        if existing_user:
            for key, value in user.items():
                setattr(existing_user, key, value)
            db.commit()
            db.refresh(existing_user)
            logger.info(f"User {existing_user.email} updated")
            return existing_user
        else:
            return add_user(user)


def update_user(user_id, updated_user):
    with get_db() as db:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            logger.error(f"User with id {user_id} not found")
            return None

        if "email" in updated_user:
            new_email = updated_user["email"]
            if new_email is not None:
                existing_user = db.query(User).filter(User.email == new_email).first()
                if existing_user and existing_user.id != user_id:
                    logger.error(f"User with email {new_email} already exists")
                    raise ValueError(f"User with email {new_email} already exists")

        for key, value in updated_user.items():
            if key == "apartment":
                if isinstance(value, dict) and "number" in value:
                    apartment = (
                        db.query(Apartment)
                        .filter(Apartment.number == value["number"])
                        .first()
                    )
                    if apartment:
                        user.apartment = apartment  # todo!: updating user shouldn't be misused to update apartment. This currently allows apartment_admins to change the apartments of other users (not just the number)
                    else:
                        logger.error(
                            f"Apartment with number {value['number']} not found"
                        )
                        raise ValueError(
                            f"Apartment with number {value['number']} not found"
                        )
            else:
                setattr(user, key, value)

        db.commit()
        db.refresh(user)
        logger.info(f"User {user.id} updated")
        return user


def delete_token(token_id):
    with get_db() as db:
        token = db.query(Token).filter(Token.id == token_id).first()
        if token:
            db.delete(token)
            db.commit()
            logger.info(f"Token {token_id} deleted")
            return True
        return False


def extend_token_expiration(token, new_expiration):
    with get_db() as db:
        token_hash = utils.hash_secret(token)
        stored_token = db.query(Token).filter(Token.token_hash == token_hash).first()
        if stored_token:
            stored_token.expiration = new_expiration
            db.commit()
            logger.info(f"Token expiration extended for user {stored_token.user_id}")
            return True
        logger.warning("Attempted to extend expiration for non-existent token")
        return False


def save_rfid(user_id, hashed_uuid, salt, last_four_digits, label):
    with get_db() as db:
        new_rfid = Rfid(
            user_id=user_id,
            hashed_uuid=hashed_uuid,
            salt=salt,
            last_four_digits=last_four_digits,
            label=label,
        )
        db.add(new_rfid)
        db.commit()
        db.refresh(new_rfid)
        logger.info(f"RFID {label} registered for user {user_id}")
        return new_rfid


def get_rfid(rfid_id):
    with get_db() as db:
        return db.query(Rfid).filter(Rfid.id == rfid_id).first()


def delete_rfid(rfid_id):
    with get_db() as db:
        rfid = db.query(Rfid).filter(Rfid.id == rfid_id).first()
        if rfid:
            db.delete(rfid)
            db.commit()
            logger.info(f"RFID {rfid.label} deleted for user {rfid.user.email}")
            return True
        logger.warning(f"Attempted to delete non-existent RFID with ID {rfid_id}")
        return False


def get_all_rfids():
    with get_db() as db:
        return db.query(Rfid).all()


def get_all_users():
    with get_db() as db:
        return db.query(User).all()


def get_user_by_login_code(login_code):
    code_hash = utils.hash_secret(login_code)
    current_time = int(time.time())

    with get_db() as db:
        user = (
            db.query(User)
            .join(LoginCode)
            .filter(
                LoginCode.code_hash == code_hash, LoginCode.expiration > current_time
            )
            .options(joinedload(User.apartment))
            .first()
        )

        return user


def is_login_code_expired(user_id, login_code, current_time):
    code_hash = utils.hash_secret(login_code)

    with get_db() as db:
        login_code = (
            db.query(LoginCode)
            .filter(LoginCode.user_id == user_id, LoginCode.code_hash == code_hash)
            .first()
        )

        return login_code is None or current_time > login_code.expiration


def remove_login_code(user_id, login_code):
    code_hash = utils.hash_secret(login_code)
    with get_db() as db:
        login_code = (
            db.query(LoginCode)
            .filter(LoginCode.user_id == user_id, LoginCode.code_hash == code_hash)
            .first()
        )
        if login_code:
            db.delete(login_code)
            db.commit()
            logger.info(f"Login code removed for user {user_id}")
            return True
        return False


def get_user_by_token(token):
    token_hash = utils.hash_secret(token)
    current_time = int(time.time())

    with get_db() as db:
        user = (
            db.query(User)
            .populate_existing()  # This bypasses SQLAlchemy's session-level cache
            .join(Token)
            .filter(Token.token_hash == token_hash, Token.expiration > current_time)
            .first()
        )

        return user


def save_token(user_id, token_hash, expiration):
    with get_db() as db:
        new_token = Token(user_id=user_id, token_hash=token_hash, expiration=expiration)
        db.add(new_token)
        db.commit()
        db.refresh(new_token)
        logger.info(f"Token added for user {user_id}")
        return new_token


def save_login_code(user_id, code_hash, expiration):
    with get_db() as db:
        new_code = LoginCode(
            user_id=user_id, code_hash=code_hash, expiration=expiration
        )
        db.add(new_code)
        db.commit()
        db.refresh(new_code)
        logger.info(f"Login code added for user {user_id}")
        return new_code


def save_pin(user_id, hashed_pin, label, salt):
    with get_db() as db:
        new_pin = Pin(user_id=user_id, hashed_pin=hashed_pin, label=label, salt=salt)
        db.add(new_pin)
        db.commit()
        db.refresh(new_pin)
        logger.info(f"Pin {label} added for user {user_id}")
        return new_pin


def get_pin(pin_id):
    with get_db() as db:
        return db.query(Pin).filter(Pin.id == pin_id).first()


def update_pin(pin_id, hashed_pin, label, salt):
    with get_db() as db:
        pin = db.query(Pin).filter(Pin.id == pin_id).first()
        if pin:
            if hashed_pin is not None:
                pin.hashed_pin = hashed_pin
            if salt is not None:
                pin.salt = salt
            pin.label = label
            db.commit()
            db.refresh(pin)
            logger.info(f"Pin {label} updated for pin {pin_id}")
            return pin
        return None


def delete_pin(pin_id):
    with get_db() as db:
        pin = db.query(Pin).filter(Pin.id == pin_id).first()
        if pin:
            db.delete(pin)
            db.commit()
            logger.info(f"Pin {pin.label} deleted for user {pin.user_id}")
            return True
        logger.warning(f"Attempted to delete non-existent pin with ID {pin_id}")
        return False


def delete_pins_by_user(user_id):
    with get_db() as db:
        pins = db.query(Pin).filter(Pin.user_id == user_id).all()
        for pin in pins:
            db.delete(pin)
        db.commit()
        logger.info(f"Deleted {len(pins)} PINs for user {user_id}")
        return len(pins)


def remove_pin(pin_id):
    with get_db() as db:
        pin = db.query(Pin).filter(Pin.id == pin_id).first()
        if pin:
            db.delete(pin)
            db.commit()
            logger.info(f"Pin {pin.label} removed for pin {pin_id}")
            return True
        return False


def get_pins_by_user(user_id):
    with get_db() as db:
        return db.query(Pin).filter(Pin.user_id == user_id).all()


def get_pins_by_apartment(apartment_id):
    with get_db() as db:
        return db.query(Pin).join(User).filter(User.apartment_id == apartment_id).all()


def get_all_pins():
    with get_db() as db:
        return db.query(Pin).all()


def remove_user(user_id):
    # Authentication credentials deliberately have no ORM cascade. Delete them
    # explicitly in the same transaction so a later SQLite primary-key reuse
    # cannot inherit access.
    from src.oauth_models import (
        OAuthAccessToken,
        OAuthAuthorizationCode,
        OAuthRefreshToken,
    )

    with get_db() as db:
        user = db.query(User).filter(User.id == user_id).first()
        if user:
            db.query(Token).filter_by(user_id=user_id).delete(
                synchronize_session=False
            )
            db.query(LoginCode).filter_by(user_id=user_id).delete(
                synchronize_session=False
            )
            db.query(APIKey).filter_by(user_id=str(user_id)).delete(
                synchronize_session=False
            )
            db.query(OAuthAuthorizationCode).filter_by(user_id=user_id).delete(
                synchronize_session=False
            )
            db.query(OAuthAccessToken).filter_by(user_id=user_id).delete(
                synchronize_session=False
            )
            db.query(OAuthRefreshToken).filter_by(user_id=user_id).delete(
                synchronize_session=False
            )
            db.delete(user)
            db.commit()
            logger.info(f"User {user.email} deleted")
            return True
        return False


def get_all_apartments():
    with get_db() as db:
        return db.query(Apartment).all()


def update_apartment(apartment_id, updated_data):
    with get_db() as db:
        apartment = db.query(Apartment).filter(Apartment.id == apartment_id).first()
        if apartment:
            for key, value in updated_data.items():
                setattr(apartment, key, value)
            db.commit()
            db.refresh(apartment)
            logger.info(f"Apartment {apartment.number} updated")
            return apartment
        return None


def remove_apartment(apartment_id):
    with get_db() as db:
        apartment = db.query(Apartment).filter(Apartment.id == apartment_id).first()
        if apartment:
            # Check if there are any users associated with this apartment
            if apartment.users:
                logger.error(
                    f"Cannot delete apartment {apartment.number} - it still has users associated with it"
                )
                return False

            db.delete(apartment)
            db.commit()
            logger.info(f"Apartment {apartment.number} deleted")
            return True
        return False


def get_apartment_pins(apartment_id):
    with get_db() as db:
        return db.query(Pin).join(User).filter(User.apartment_id == apartment_id).all()


def get_user_pins(user_id):
    with get_db() as db:
        return db.query(Pin).filter(Pin.user_id == user_id).all()


def get_apartment_rfids(apartment_id):
    with get_db() as db:
        return db.query(Rfid).join(User).filter(User.apartment_id == apartment_id).all()


def get_user_rfids(user_id):
    with get_db() as db:
        return db.query(Rfid).filter(Rfid.user_id == user_id).all()


def add_recurring_schedule(user_id, day_of_week, start_time, end_time):
    with get_db() as db:
        new_schedule = RecurringSchedule(
            user_id=user_id,
            day_of_week=day_of_week,
            start_time=start_time,
            end_time=end_time,
        )
        db.add(new_schedule)
        db.commit()
        db.refresh(new_schedule)
        logger.info(f"Recurring guest schedule added for user {user_id}")
        return new_schedule


def add_one_time_access(user_id, start_date, end_date, start_time, end_time):
    with get_db() as db:
        new_access = OneTimeAccess(
            user_id=user_id,
            start_date=start_date,
            end_date=end_date,
            start_time=start_time,
            end_time=end_time,
        )
        db.add(new_access)
        db.commit()
        db.refresh(new_access)
        logger.info(f"One-time guest access added for user {user_id}")
        return new_access


def get_one_time_accesses_by_user(user_id):
    with get_db() as db:
        return db.query(OneTimeAccess).filter(OneTimeAccess.user_id == user_id).all()


def get_recurring_schedules_by_user(user_id):
    with get_db() as db:
        return (
            db.query(RecurringSchedule)
            .filter(RecurringSchedule.user_id == user_id)
            .all()
        )


def user_has_schedules(user_id):
    if user_id is None:
        return False

    with get_db() as db:
        has_recurring = (
            db.query(RecurringSchedule)
            .filter(RecurringSchedule.user_id == user_id)
            .first()
            is not None
        )
        if has_recurring:
            return True

        return (
            db.query(OneTimeAccess).filter(OneTimeAccess.user_id == user_id).first()
            is not None
        )


def get_recurring_schedule(schedule_id):
    with get_db() as db:
        return (
            db.query(RecurringSchedule)
            .filter(RecurringSchedule.id == schedule_id)
            .first()
        )


def get_one_time_access(access_id):
    with get_db() as db:
        return db.query(OneTimeAccess).filter(OneTimeAccess.id == access_id).first()


def remove_recurring_schedule(schedule_id):
    with get_db() as db:
        schedule = (
            db.query(RecurringSchedule)
            .filter(RecurringSchedule.id == schedule_id)
            .first()
        )
        if schedule:
            db.delete(schedule)
            db.commit()
            logger.info(f"Recurring guest schedule {schedule_id} removed")
            return True
        return False


def remove_one_time_access(access_id):
    with get_db() as db:
        access = db.query(OneTimeAccess).filter(OneTimeAccess.id == access_id).first()
        if access:
            db.delete(access)
            db.commit()
            logger.info(f"One-time guest access {access_id} removed")
            return True
        return False


def is_user_allowed_access(user_id):
    with get_db() as db:
        user = db.query(User).filter(User.id == user_id).first()
        if not user or not user.is_active:  # Check if user exists and is active
            return False

        if user.role == "guest":
            # First check if the user has any schedules at all
            has_recurring = (
                db.query(RecurringSchedule)
                .filter(RecurringSchedule.user_id == user_id)
                .first()
                is not None
            )

            has_one_time = (
                db.query(OneTimeAccess).filter(OneTimeAccess.user_id == user_id).first()
                is not None
            )

            # If no schedules exist, allow access
            if not has_recurring and not has_one_time:
                logger.info("Guest user has no schedules - allowing access")
                return True

            now = datetime.datetime.now()
            current_time = now.time()
            current_date = now.date()
            current_day = now.weekday()

            # Check recurring schedule
            recurring_access = (
                db.query(RecurringSchedule)
                .filter(
                    RecurringSchedule.user_id == user_id,
                    RecurringSchedule.day_of_week == current_day,
                    RecurringSchedule.start_time <= current_time,
                    RecurringSchedule.end_time >= current_time,
                )
                .first()
            )

            if recurring_access:
                return True

            # Check one-time access
            one_time_access = (
                db.query(OneTimeAccess)
                .filter(
                    OneTimeAccess.user_id == user_id,
                    OneTimeAccess.start_date <= current_date,
                    OneTimeAccess.end_date >= current_date,
                    OneTimeAccess.start_time <= current_time,
                    OneTimeAccess.end_time >= current_time,
                )
                .first()
            )

            return one_time_access is not None

        # Non-guest users need to be active, which we checked at the start.
        # If they are active and not guests, they are allowed access.
        return True


def get_all_api_keys():
    with get_db() as db:
        return db.query(APIKey).all()


def get_apartment_api_keys(apartment_id):
    with get_db() as db:
        return (
            db.query(APIKey).join(User).filter(User.apartment_id == apartment_id).all()
        )


def get_user_api_keys(user_id):
    with get_db() as db:
        return db.query(APIKey).filter(APIKey.user_id == user_id).all()


def add_api_key(suffix, key_hash, description, user_id, scope="full"):
    with get_db() as db:
        api_key = APIKey(
            key_suffix=suffix,
            key_hash=key_hash,
            description=description,
            user_id=user_id,
            scope=scope,
        )
        db.add(api_key)
        db.commit()
        db.refresh(api_key)
        return api_key


def delete_api_key(key_suffix):
    with get_db() as db:
        api_key = db.query(APIKey).filter(APIKey.key_suffix == key_suffix).first()
        if api_key:
            db.delete(api_key)
            db.commit()
            return True
        return False


def get_api_key(key_suffix):
    with get_db() as db:
        return db.query(APIKey).filter(APIKey.key_suffix == key_suffix).first()


def get_api_key_owner(user_id):
    with get_db() as db:
        return db.query(User).filter(User.id == user_id).first()
