"""Interview preparation graph.

Runs once per attempt: generate the questions, then build a rubric that scores
those exact questions. The rubric depends on the questions, so this is a
sequence rather than two independent calls.

Answering and scoring are not in this graph. They are request-scoped — one
answer in, one evaluation out — and the transcript that ties them together
lives in the database.
"""

from langgraph.graph import END, START, StateGraph

from app.graphs.interview.generate_criteria import generate_criteria
from app.graphs.interview.generate_questions import generate_questions
from app.graphs.interview.interview_state import InterviewPrepState


def build_interview_prep_graph():
    graph = StateGraph(InterviewPrepState)

    graph.add_node("generate_questions", generate_questions)
    graph.add_node("generate_criteria", generate_criteria)

    graph.add_edge(START, "generate_questions")
    graph.add_edge("generate_questions", "generate_criteria")
    graph.add_edge("generate_criteria", END)

    return graph.compile()


graph = build_interview_prep_graph()

interview_prep_graph = graph
