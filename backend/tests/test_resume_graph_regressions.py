"""Regression tests for the six Phase 0 resume-graph bugs.

Each test names the bug it guards. They failed before the Phase 0 fixes.
"""

import pytest

from app.graphs.resume.workflow import NOT_QUALIFIED, QUALIFIED, graph, route_analysis
from tests.conftest import STRONG_RESUME, WEAK_RESUME, build_docx, build_pdf


class TestLoadDocumentKey:
    """Bug 1: returned {"document": ...} while every downstream node read
    state["documents"], so clean_documents raised KeyError immediately."""

    def test_returns_documents_plural(self, weak_pdf):
        from app.graphs.resume.load_document import load_document

        result = load_document({"resume_path": str(weak_pdf), "resume_filename": "weak.pdf"})

        assert "documents" in result
        assert "document" not in result
        assert result["documents"]

    def test_graph_reaches_analysis(self, weak_pdf, screener):
        """The KeyError meant the graph never got past its first edge."""
        graph.invoke({
            "applicant": _applicant(),
            "resume_path": str(weak_pdf),
            "resume_filename": "weak.pdf",
            "user_id": "u1",
            "resume_id": "r1",
        })

        assert screener.calls == 1


class TestAnalysisPersisted:
    """Bug 2: `analysis.qualified | "NOT_QUALIFIED"` raised TypeError and
    discarded the entire ResumeAnalyzeResponse."""

    def test_no_typeerror_and_analysis_kept(self, weak_pdf, screener, coach):
        state = graph.invoke({
            "applicant": _applicant(),
            "resume_path": str(weak_pdf),
            "resume_filename": "weak.pdf",
            "user_id": "u1",
            "resume_id": "r1",
        })

        assert state["analysis"] is not None
        assert state["is_qualified"] is False
        # The gaps the applicant needs must survive to the end of the graph.
        assert state["analysis"].missing_required_skills == ["Python", "Kubernetes"]

    def test_is_qualified_is_a_bool(self, weak_pdf, screener, coach):
        state = graph.invoke({
            "applicant": _applicant(), "resume_path": str(weak_pdf),
            "resume_filename": "weak.pdf", "user_id": "u1", "resume_id": "r1",
        })

        assert isinstance(state["is_qualified"], bool)


class TestRejectionRouting:
    """Bug 3: NOT_QUALIFIED routed straight to END, so a rejected applicant
    received no guidance at all."""

    def test_route_selects_coaching_when_unqualified(self):
        assert route_analysis({"is_qualified": False}) == NOT_QUALIFIED
        assert route_analysis({}) == NOT_QUALIFIED  # missing key must not qualify

    def test_route_selects_indexing_when_qualified(self):
        assert route_analysis({"is_qualified": True}) == QUALIFIED

    def test_rejection_produces_a_coaching_plan(self, weak_pdf, screener, coach):
        state = graph.invoke({
            "applicant": _applicant(), "resume_path": str(weak_pdf),
            "resume_filename": "weak.pdf", "user_id": "u1", "resume_id": "r1",
        })

        assert coach.calls == 1
        plan = state["coaching"]
        assert plan.skill_gaps and plan.learning_path and plan.resume_improvements

    def test_coach_receives_the_analysis(self, weak_pdf, screener, coach):
        graph.invoke({
            "applicant": _applicant(), "resume_path": str(weak_pdf),
            "resume_filename": "weak.pdf", "user_id": "u1", "resume_id": "r1",
        })

        assert "SCREENING RESULT" in coach.last_prompt
        assert "missing_required_skills" in coach.last_prompt

    def test_qualified_path_skips_coaching(self, strong_pdf, screener, coach):
        state = graph.invoke({
            "applicant": _applicant(), "resume_path": str(strong_pdf),
            "resume_filename": "strong.pdf", "user_id": "u1", "resume_id": "r1",
        })

        assert state["is_qualified"] is True
        assert coach.calls == 0
        assert state.get("coaching") is None

    def test_graph_has_no_edge_from_analysis_to_end(self):
        """The dead end this whole feature exists to remove."""
        edges = graph.get_graph().edges
        assert not [
            edge for edge in edges
            if edge.source == "analyze_resume" and edge.target == "__end__"
        ]


class TestChunkMetadataStamping:
    """Bug 4: chunks were saved without user_id/resume_id, so scoped retrieval
    could never match anything."""

    def test_metadata_stamped_before_write(self, monkeypatch):
        import app.graphs.resume.save_chunks as module
        from langchain_core.documents import Document

        written = {}

        class FakeStore:
            def add_documents(self, docs):
                written["docs"] = docs

        monkeypatch.setattr(module, "get_vectorstore", lambda: FakeStore())

        module.save_document({
            "chunks": [Document(page_content="chunk")],
            "user_id": "user-7",
            "resume_id": "resume-9",
        })

        assert written["docs"][0].metadata["user_id"] == "user-7"
        assert written["docs"][0].metadata["resume_id"] == "resume-9"

    def test_indexing_degrades_when_store_unavailable(self, monkeypatch):
        import app.graphs.resume.save_chunks as module
        from app.helpers.qdrant import VectorStoreUnavailable
        from langchain_core.documents import Document

        def unavailable():
            raise VectorStoreUnavailable("qdrant off")

        monkeypatch.setattr(module, "get_vectorstore", unavailable)

        result = module.save_document({
            "chunks": [Document(page_content="c")], "user_id": "u", "resume_id": "r",
        })

        # Screening must not fail just because the vector store is down.
        assert result == {"indexed": False}


class TestScopedRetrieval:
    """Bug 5: retrieve() read state["applicant"].id, a field ApplicantDetail
    does not have, so it raised AttributeError."""

    def test_applicant_detail_still_has_no_id(self):
        from app.schemas.applicant_details import ApplicantDetail

        assert "id" not in ApplicantDetail.model_fields

    def test_retrieve_skips_when_not_indexed(self):
        from app.graphs.resume.retrieve import retrieve

        assert retrieve({"indexed": False}) == {"retrieved_documents": []}

    def test_retrieve_filters_on_user_and_resume(self, monkeypatch):
        import app.graphs.resume.retrieve as module

        captured = {}

        class FakeClient:
            def scroll(self, **kwargs):
                captured.update(kwargs)
                return [], None

        monkeypatch.setattr(module, "get_client", lambda: FakeClient())

        module.retrieve({"indexed": True, "user_id": "user-7", "resume_id": "resume-9"})

        keys = {c.key: c.match.value for c in captured["scroll_filter"].must}
        assert keys == {"metadata.user_id": "user-7", "metadata.resume_id": "resume-9"}


class TestDocumentFormats:
    """Bug 6: DOCX uploads were written to a .pdf temp file and handed to a PDF
    parser, despite DOCX being a documented format."""

    def test_docx_paragraphs_and_tables_parsed(self, tmp_path):
        from app.graphs.resume.load_document import load_document

        path = build_docx(
            tmp_path / "r.docx", STRONG_RESUME,
            table=("Certification", "AWS Solutions Architect Associate"),
        )

        result = load_document({"resume_path": str(path), "resume_filename": "r.docx"})
        text = result["documents"][0].page_content

        assert "Daniel Reyes" in text
        # Many resumes are table-based; paragraphs alone would drop this.
        assert "AWS Solutions Architect Associate" in text

    def test_unsupported_format_rejected(self, tmp_path):
        from app.graphs.resume.load_document import (
            UnsupportedResumeFormat,
            load_document,
        )

        path = tmp_path / "resume.txt"
        path.write_text("plain text resume")

        with pytest.raises(UnsupportedResumeFormat):
            load_document({"resume_path": str(path), "resume_filename": "resume.txt"})

    def test_empty_document_rejected(self, tmp_path):
        from app.graphs.resume.load_document import (
            UnsupportedResumeFormat,
            load_document,
        )

        path = build_pdf(tmp_path / "blank.pdf", [])

        with pytest.raises(UnsupportedResumeFormat, match="No readable text"):
            load_document({"resume_path": str(path), "resume_filename": "blank.pdf"})


class TestStateIsSerializable:
    """The state held a live vector-store client, which blocks checkpointing —
    and checkpointing is what a resumable interview will need."""

    def test_no_client_handles_in_state(self):
        from app.graphs.resume.resume_state import ResumeState

        annotations = {k: str(v) for k, v in ResumeState.__annotations__.items()}
        assert not [k for k, v in annotations.items() if "FAISS" in v or "VectorStore" in v]


def _applicant():
    from app.schemas.applicant_details import ApplicantDetail
    from tests.conftest import JOB

    return ApplicantDetail(
        applicant_name="Test Applicant",
        applicant_email="test@example.com",
        job_applied_details=JOB,
    )
