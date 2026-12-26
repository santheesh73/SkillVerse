"""Durable operation leases stored with the owning session revision."""

from datetime import UTC, datetime, timedelta
from typing import Literal, TypedDict

LEASE_SECONDS = 300


class Job(TypedDict):
    state: Literal["running", "retryable_failure", "completed"]
    attempts: int
    expires_at: str | None


def running(job: Job | None) -> bool:
    return bool(
        job
        and job["state"] == "running"
        and job["expires_at"]
        and datetime.fromisoformat(job["expires_at"]) > datetime.now(UTC)
    )


def claim(previous: Job | None) -> Job:
    return {
        "state": "running",
        "attempts": (previous["attempts"] if previous else 0) + 1,
        "expires_at": (
            datetime.now(UTC) + timedelta(seconds=LEASE_SECONDS)
        ).isoformat(),
    }


def settle(job: Job, state: Literal["retryable_failure", "completed"]) -> None:
    job["state"] = state
    job["expires_at"] = None
