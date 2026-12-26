from datetime import UTC, datetime, timedelta
from secrets import token_urlsafe
from uuid import NAMESPACE_URL, uuid4, uuid5

from sqlalchemy import (
    JSON,
    DateTime,
    Integer,
    String,
    create_engine,
    delete,
    select,
    update,
)
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker


class Base(DeclarativeBase):
    pass


class Identity(Base):
    __tablename__ = "demo_identities"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    token: Mapped[str] = mapped_column(String(64), unique=True)
    expires: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Record(Base):
    __tablename__ = "learning_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    owner: Mapped[str] = mapped_column(String(64), index=True)
    kind: Mapped[str] = mapped_column(String(16))
    created: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revision: Mapped[int] = mapped_column(Integer)
    payload: Mapped[dict] = mapped_column(JSON)


class Repository:
    def __init__(self, url: str):
        url = url.replace("postgresql://", "postgresql+psycopg://", 1)
        self.engine = create_engine(url, pool_pre_ping=True)
        self.connect = sessionmaker(self.engine)

    def new_identity(self) -> str:
        from hashlib import sha256

        token = token_urlsafe(32)
        with self.connect.begin() as db:
            db.add(
                Identity(
                    id=str(uuid4()),
                    token=sha256(token.encode()).hexdigest(),
                    expires=datetime.now(UTC) + timedelta(days=7),
                )
            )
        return token

    def identify(self, token: str) -> str | None:
        from hashlib import sha256

        with self.connect() as db:
            return db.scalar(
                select(Identity.id).where(
                    Identity.token == sha256(token.encode()).hexdigest(),
                    Identity.expires > datetime.now(UTC),
                )
            )

    def create(self, owner: str, kind: str, key: str, payload: dict) -> None:
        with self.connect.begin() as db:
            db.add(
                Record(
                    id=key,
                    owner=owner,
                    kind=kind,
                    revision=0,
                    payload=payload,
                    created=datetime.now(UTC),
                )
            )

    def get(self, owner: str, kind: str, key: str) -> tuple[int, dict] | None:
        with self.connect() as db:
            row = db.scalar(
                select(Record).where(
                    Record.id == key,
                    Record.owner == owner,
                    Record.kind == kind,
                )
            )
            return (row.revision, row.payload) if row else None

    def list(self, owner: str, kind: str) -> list[dict]:
        with self.connect() as db:
            return list(
                db.scalars(
                    select(Record.payload)
                    .where(
                        Record.owner == owner,
                        Record.kind == kind,
                    )
                    .order_by(Record.created, Record.id)
                )
            )

    def save(
        self, owner: str, kind: str, key: str, revision: int, payload: dict
    ) -> bool:
        with self.connect.begin() as db:
            result = db.execute(
                update(Record)
                .where(
                    Record.id == key,
                    Record.owner == owner,
                    Record.kind == kind,
                    Record.revision == revision,
                )
                .values(payload=payload, revision=revision + 1)
            )
            return result.rowcount == 1

    def remove(self, owner: str, session_id: str) -> bool:
        with self.connect.begin() as db:
            result = db.execute(
                delete(Record).where(
                    Record.owner == owner,
                    Record.kind == "session",
                    Record.id == session_id,
                )
            )
            return result.rowcount == 1

    @staticmethod
    def profile_key(owner: str) -> str:
        return str(uuid5(NAMESPACE_URL, f"skillverse:profile:{owner}"))

    def profile(self, owner: str) -> dict:
        current = self.get(owner, "profile", self.profile_key(owner))
        return current[1] if current else {}

    def patch_profile(self, owner: str, patch: dict) -> dict | None:
        key = self.profile_key(owner)
        for _ in range(3):
            current = self.get(owner, "profile", key)
            if current:
                revision, payload = current
                updated = payload | patch
                if self.save(owner, "profile", key, revision, updated):
                    return updated
            else:
                try:
                    self.create(owner, "profile", key, patch)
                except IntegrityError:
                    if self.get(owner, "profile", key) is None:
                        raise
                else:
                    return patch
        return None
