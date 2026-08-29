from pathlib import Path
from uuid import UUID

from knowledge.project_model.models import InterviewState, utc_now


class InterviewNotFoundError(KeyError):
    pass


class InterviewStore:
    def __init__(self, storage_path: Path) -> None:
        self.path = storage_path / "interviews"
        self.path.mkdir(parents=True, exist_ok=True)

    def create(self, state: InterviewState) -> InterviewState:
        return self.save(state)

    def get(self, interview_id: UUID) -> InterviewState:
        state_path = self.path / f"{interview_id}.json"
        if not state_path.is_file():
            raise InterviewNotFoundError(interview_id)
        return InterviewState.model_validate_json(state_path.read_text(encoding="utf-8"))

    def save(self, state: InterviewState) -> InterviewState:
        state.updated_at = utc_now()
        state_path = self.path / f"{state.id}.json"
        state_path.write_text(state.model_dump_json(indent=2), encoding="utf-8")
        return state