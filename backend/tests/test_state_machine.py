from app.core import state_machine as sm
from app.models import RunStatus, TaskStatus


def test_run_transition() -> None:
    assert sm.can_transition_run(RunStatus.PENDING, RunStatus.RUNNING) is True
    assert sm.can_transition_run(RunStatus.RUNNING, RunStatus.COMPLETED) is True
    assert sm.can_transition_run(RunStatus.COMPLETED, RunStatus.FAILED) is False


def test_task_failure_and_backoff() -> None:
    d = sm.task_failure_decision(1, max_retries=3)
    assert d.next_status == TaskStatus.RETRYING
    d2 = sm.task_failure_decision(4, max_retries=3)
    assert d2.next_status == TaskStatus.DEAD_LETTER
    assert sm.backoff_seconds(0) == 1
    assert sm.backoff_seconds(2) == 4
