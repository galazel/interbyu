from langgraph.graph import StateGraph, START, END

from app.graphs.resume_analyze.application_state import ApplicantState

from app.graphs.resume_analyze.load_document import load_document
from app.graphs.resume_analyze.clean_documents import clean_documents
from app.graphs.resume_analyze.split_documents import split_document
from app.graphs.resume_analyze.save_chunks import save_document
from app.graphs.resume_analyze.retrieve import retrieve
from app.graphs.resume_analyze.analyze_data import analyze_applicant_detail


def route_analysis(state: ApplicantState):
    if state["is_qualified"]:
        return "QUALIFIED"

    return "NOT_QUALIFIED"


def resume_analyze_graph():

    graph = StateGraph(ApplicantState)

    graph.add_node("load_document", load_document)
    graph.add_node("clean_documents", clean_documents)
    graph.add_node("split_document", split_document)
    graph.add_node("save_chunks", save_document)
    graph.add_node("retrieve", retrieve)
    graph.add_node("analyze_resume", analyze_applicant_detail)

    graph.add_edge(START, "load_document")
    graph.add_edge("load_document", "clean_documents")
    graph.add_edge("clean_documents", "analyze_resume")

    graph.add_conditional_edges(
        "analyze_resume",
        route_analysis,
        {
            "QUALIFIED": "split_document",
            "NOT_QUALIFIED": END,
        }
    )
    graph.add_edge("split_document", "save_chunks")
    graph.add_edge("save_chunks", END)

    return graph.compile()

graph = resume_analyze_graph()