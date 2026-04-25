from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum, auto
from typing import Literal, Optional, Tuple

from app.models.run import RunStatus, TaskStatus


class InvalidTransitionError(ValueError):
    def __init__(self, from_state: str, to_state: str) -> None:
        super().__init__(f"Invalid run transition: {from_state!r} -> {to_state!r}")


RUN_TRANSITIONS: dict[RunStatus, frozenset[RunStatus]] = {
    RunStatus.PENDING: frozenset({RunStatus.RUNNING, RunStatus.CANCELLED}),
    RunStatus.RUNNING: frozenset(
        {RunStatus.COMPLETED, RunStatus.FAILED, RunStatus.CANCELLED}
    ),
    RunStatus.COMPLETED: frozenset(),
    RunStatus.FAILED: frozenset(),
    RunStatus.CANCELLED: frozenset(),
}

TASK_TRANSITIONS: dict[TaskStatus, frozenset[TaskStatus]] = {
    TaskStatus.PENDING: frozenset(
        {TaskStatus.RUNNING, TaskStatus.CANCELLED}
    ),
    TaskStatus.RUNNING: frozenset(
        {
            TaskStatus.COMPLETED,
            TaskStatus.FAILED,
            TaskStatus.RETRYING,
            TaskStatus.DEAD_LETTER,
            TaskStatus.CANCELLED,
        }
    ),
    TaskStatus.RETRYING: frozenset(
        {TaskStatus.RUNNING, TaskStatus.FAILED, TaskStatus.DEAD_LETTER, TaskStatus.COMPLETED}
    ),
    TaskStatus.COMPLETED: frozenset(),
    TaskStatus.FAILED: frozenset({TaskStatus.RETRYING, TaskStatus.DEAD_LETTER}),
    TaskStatus.DEAD_LETTER: frozenset(),
    TaskStatus.CANCELLED: frozenset(),
}


def can_transition_run(
    from_status: RunStatus, to_status: RunStatus
) -> bool:
    allowed = RUN_TRANSITIONS.get(from_status)
    if allowed is None:
        return False
    return to_status in allowed


def can_transition_task(
    from_status: TaskStatus, to_status: TaskStatus
) -> bool:
    allowed = TASK_TRANSITIONS.get(from_status)
    if allowed is None:
        return False
    return to_status in allowed


def assert_run_transition(
    from_status: RunStatus, to_status: RunStatus
) -> None:
    if not can_transition_run(from_status, to_status):
        raise InvalidTransitionError(
            from_status.value, to_status.value
        )


@dataclass(frozen=True)
class TaskFailureDecision:
    next_status: TaskStatus
    requeue: bool


def task_failure_decision(attempt: int, max_retries: int) -> TaskFailureDecision:
    """
    attempt: 1-based count of the failed run (first failure => 1).
    max_retries: how many re-executions to allow after failures (3 => up to 4 total attempts).
    """
    if attempt <= max_retries:
        return TaskFailureDecision(TaskStatus.RETRYING, True)
    return TaskFailureDecision(TaskStatus.DEAD_LETTER, False)


def backoff_seconds(attempt: int) -> int:
    """2^n second delay, n=attempt (0 -> 1 second)."""
    n = max(0, int(attempt))
    return 2**n
