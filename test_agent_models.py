"""Regression tests for Jarvis's dependency-free agent task models."""

import unittest

from agent_models import SCHEMA_VERSION, StepStatus, TaskPlan, TaskStep


class TaskPlanModelTests(unittest.TestCase):
    def test_round_trip_preserves_plan_and_step_data(self):
        plan = TaskPlan(goal="Prepare a study session", steps=(
            TaskStep(title="Choose a topic", step_id="step-1"),
            TaskStep(title="Make practice questions", step_id="step-2", status=StepStatus.COMPLETED),
        ), plan_id="plan-1", created_at="2027-01-02T00:00:00+00:00")

        self.assertEqual(TaskPlan.from_dict(plan.to_dict()), plan)

    def test_duplicate_step_ids_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "unique"):
            TaskPlan(goal="Goal", steps=(
                TaskStep(title="First", step_id="same"),
                TaskStep(title="Second", step_id="same"),
            ))

    def test_blank_goal_and_step_title_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "goal"):
            TaskPlan(goal="  ", steps=())
        with self.assertRaisesRegex(ValueError, "title"):
            TaskStep(title="\n")

    def test_unknown_status_is_rejected_when_loading(self):
        data = TaskPlan(goal="Goal", steps=(TaskStep(title="Step", step_id="s1"),)).to_dict()
        data["steps"][0]["status"] = "approved_and_running"
        with self.assertRaisesRegex(ValueError, "status"):
            TaskPlan.from_dict(data)

    def test_unknown_schema_version_is_not_silently_loaded(self):
        data = TaskPlan(goal="Goal", steps=()).to_dict()
        data["schema_version"] = SCHEMA_VERSION + 1
        with self.assertRaisesRegex(ValueError, "schema version"):
            TaskPlan.from_dict(data)

    def test_missing_fields_are_reported(self):
        with self.assertRaisesRegex(ValueError, "missing required field"):
            TaskPlan.from_dict({"schema_version": SCHEMA_VERSION})


if __name__ == "__main__":
    unittest.main()
