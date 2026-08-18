from langgraph.graph import END, START, StateGraph

from app.graphs.resume.analyze_data import analyze_applicant_detail
from app.graphs.resume.clean_documents import clean_documents
from app.graphs.resume.coaching_plan import build_coaching_plan
from app.graphs.resume.load_document import load_document
from app.graphs.resume.resume_state import ResumeState
from app.graphs.resume.retrieve import retrieve
from app.graphs.resume.save_chunks import save_document
from app.graphs.resume.split_documents import split_document

QUALIFIED = "QUALIFIED"
NOT_QUALIFIED = "NOT_QUALIFIED"


def route_analysis(state: ResumeState) -> str:
    return QUALIFIED if state.get("is_qualified") else NOT_QUALIFIED


def build_resume_graph():
    graph = StateGraph(ResumeState)

    graph.add_node("load_document", load_document)
    graph.add_node("clean_documents", clean_documents)
    graph.add_node("analyze_resume", analyze_applicant_detail)
    graph.add_node("split_document", split_document)
    graph.add_node("save_chunks", save_document)
    graph.add_node("retrieve", retrieve)
    graph.add_node("coaching_plan", build_coaching_plan)

    graph.add_edge(START, "load_document")
    graph.add_edge("load_document", "clean_documents")
    graph.add_edge("clean_documents", "analyze_resume")

    graph.add_conditional_edges(
        "analyze_resume",
        route_analysis,
        {
            # Qualified applicants get their resume indexed for question generation.
            QUALIFIED: "split_document",
            # Rejected applicants get a coaching plan instead of a dead end.
            NOT_QUALIFIED: "coaching_plan",
        },
    )

    graph.add_edge("split_document", "save_chunks")
    graph.add_edge("save_chunks", "retrieve")
    graph.add_edge("retrieve", END)
    graph.add_edge("coaching_plan", END)

    return graph.compile()


graph = build_resume_graph()

# Backwards-compatible alias for existing imports.
resume_analyze_graph = graph
