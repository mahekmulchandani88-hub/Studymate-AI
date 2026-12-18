from typing import TypedDict, Any

class StudyState(TypedDict, total=False):
    pdf_text: str
    goal: str
    deadline_days: int
    index: Any            # retrieval index (in-memory)
    topics: list
    schedule: dict
    resources: dict
    quiz: list
    quiz_answers: dict
    scores: dict
    weak_topics: list
    round: int
    status: str
    log: list