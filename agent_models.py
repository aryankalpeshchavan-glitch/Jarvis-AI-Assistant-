"""Small, dependency-free data models for Jarvis's future task planner.

These models describe proposed work only. They do not execute tools, grant
permissions, or treat a model-generated plan as user approval.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4

SCHEMA_VERSION = 1


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class StepStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass(frozen=True)
class TaskStep:
    """One inspectable unit of a plan; status changes require a new instance."""

    title: str
    step_id: str = field(default_factory=lambda: str(uuid4()))
    status: StepStatus = StepStatus.PENDING

    def __post_init__(self) -> None:
        if not isinstance(self.title, str) or not self.title.strip():
            raise ValueError("step title must be a non-empty string")
        if not isinstance(self.step_id, str) or not self.step_id.strip():
            raise ValueError("step_id must be a non-empty string")
        if not isinstance(self.status, StepStatus):
            try:
                object.__setattr__(self, "status", StepStatus(self.status))
            except (TypeError, ValueError) as exc:
                raise ValueError("unknown task step status") from exc

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "TaskStep":
        if not isinstance(data, dict):
            raise ValueError("step must be an object")
        try:
            return cls(title=data["title"], step_id=data["step_id"], status=data["status"])
        except KeyError as exc:
            raise ValueError(f"step is missing required field: {exc.args[0]}") from exc


@dataclass(frozen=True)
class TaskPlan:
    """Versioned task plan metadata; deliberately contains no executable code."""

    goal: str
    steps: tuple[TaskStep, ...]
    plan_id: str = field(default_factory=lambda: str(uuid4()))
    schema_version: int = SCHEMA_VERSION
    created_at: str = field(default_factory=_utc_now)

    def __post_init__(self) -> None:
        if not isinstance(self.goal, str) or not self.goal.strip():
            raise ValueError("goal must be a non-empty string")
        if not isinstance(self.plan_id, str) or not self.plan_id.strip():
            raise ValueError("plan_id must be a non-empty string")
        if self.schema_version != SCHEMA_VERSION:
            raise ValueError(f"unsupported task-plan schema version: {self.schema_version}")
        if not isinstance(self.steps, tuple) or any(not isinstance(s, TaskStep) for s in self.steps):
            raise ValueError("steps must be a tuple of TaskStep objects")
        ids = [step.step_id for step in self.steps]
        if len(ids) != len(set(ids)):
            raise ValueError("step IDs must be unique within a plan")

    def to_dict(self) -> dict[str, Any]:
        """Return JSON-compatible data with enum values represented as strings."""
        return {
            "schema_version": self.schema_version,
            "plan_id": self.plan_id,
            "goal": self.goal,
            "created_at": self.created_at,
            "steps": [
                {"step_id": step.step_id, "title": step.title, "status": step.status.value}
                for step in self.steps
            ],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "TaskPlan":
        if not isinstance(data, dict):
            raise ValueError("task plan must be an object")
        try:
            raw_steps = data["steps"]
            if not isinstance(raw_steps, list):
                raise ValueError("steps must be a list")
            return cls(
                schema_version=data["schema_version"],
                plan_id=data["plan_id"],
                goal=data["goal"],
                created_at=data["created_at"],
                steps=tuple(TaskStep.from_dict(step) for step in raw_steps),
            )
        except KeyError as exc:
            raise ValueError(f"task plan is missing required field: {exc.args[0]}") from exc
