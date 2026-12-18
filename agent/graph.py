from langgraph.graph import StateGraph, START, END
from agent.state import StudyState
from agent import tools as T

MAX_ROUNDS = 3
PASS_MARK = 0.6


def _log(state, msg):
    return state.get("log", []) + [msg]


# ---------- nodes ----------
def extract_topics(state):
    chunks = T.chunk_text(state["pdf_text"])
    index = T.build_index(chunks)
    sample = "\n".join(chunks[::max(1, len(chunks) // 8)][:8])
    topics = T.llm_json(
        "List the 6-10 main study topics in this material as a JSON array "
        f"of short strings.\n\n{sample[:6000]}")
    topics = [str(t) for t in topics]
    return {"index": index, "topics": topics,
            "log": _log(state, f"📚 Split material into {len(chunks)} chunks, found {len(topics)} topics")}


def make_plan(state):
    schedule = T.llm_json(
        f'Create a {state["deadline_days"]}-day study plan for the goal: "{state["goal"]}". '
        f'Topics: {state["topics"]}. Return a JSON object mapping "Day 1", "Day 2", ... '
        f'to arrays of topics from the list. Make the last day revision.')
    return {"schedule": schedule,
            "log": _log(state, f"🗓️ Built a {len(schedule)}-day schedule")}


def find_resources(state):
    targets = state.get("weak_topics") or state["topics"][:3]
    resources = dict(state.get("resources", {}))
    for t in targets:
        resources[t] = T.web_search(f"{t} tutorial explained")
    return {"resources": resources,
            "log": _log(state, f"🔎 Searched the web for resources on: {', '.join(targets)}")}


def make_quiz(state):
    targets = state.get("weak_topics") or state["topics"][:4]
    quiz, seen = [], []
    for t in targets:
        try:
            ctx = T.retrieve_from_pdf(state["index"], t, k=2)
            for q in T.generate_quiz(t, ctx, n=3, avoid=seen)[:2]:
                key = q["question"].strip().lower()
                if key not in [s.lower() for s in seen]:
                    seen.append(q["question"].strip())
                    quiz.append(q)
        except Exception:
            continue  # skip a topic if generation fails
    return {"quiz": quiz, "quiz_answers": {},
            "log": _log(state, f"❓ Generated {len(quiz)} questions on: {', '.join(targets)}")}

def grade(state):
    per_topic = {}
    for i, q in enumerate(state["quiz"]):
        right = state["quiz_answers"].get(i) == q["correct"]
        per_topic.setdefault(q["topic"], []).append(right)
    scores = dict(state.get("scores", {}))
    for t, results in per_topic.items():
        scores[t] = sum(results) / len(results)
    weak = [t for t, s in scores.items() if s < PASS_MARK]
    return {"scores": scores, "weak_topics": weak,
            "log": _log(state, f"📊 Graded quiz. Weak topics: {weak or 'none'}")}


def replan(state):
    rnd = state.get("round", 0) + 1
    weak = state["weak_topics"]
    schedule = dict(state["schedule"])
    if weak:
        schedule[f"Extra revision (round {rnd})"] = weak
        msg = f"🔁 Added revision session for {', '.join(weak)}"
        status = "needs_revision"
    else:
        msg = "🏆 All topics above pass mark"
        status = "mastered"
    return {"round": rnd, "schedule": schedule, "status": status,
            "log": _log(state, msg)}


# ---------- decisions ----------
def route_entry(state):
    # answers present -> user just took the quiz -> grade them
    return "grade" if state.get("quiz_answers") else "extract_topics"


def should_continue(state):
    if state["weak_topics"] and state["round"] < MAX_ROUNDS:
        return "retry"
    return "done"


# ---------- graph ----------
def build_graph():
    g = StateGraph(StudyState)
    g.add_node("extract_topics", extract_topics)
    g.add_node("make_plan", make_plan)
    g.add_node("find_resources", find_resources)
    g.add_node("make_quiz", make_quiz)
    g.add_node("grade", grade)
    g.add_node("replan", replan)

    g.add_conditional_edges(START, route_entry,
                            {"grade": "grade", "extract_topics": "extract_topics"})
    g.add_edge("extract_topics", "make_plan")
    g.add_edge("make_plan", "find_resources")
    g.add_edge("find_resources", "make_quiz")
    g.add_edge("make_quiz", END)          # pause: wait for the user's answers
    g.add_edge("grade", "replan")
    g.add_conditional_edges("replan", should_continue,
                            {"retry": "find_resources", "done": END})
    return g.compile()