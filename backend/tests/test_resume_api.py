"""HTTP contract for the screening endpoint.

Before Phase 0 the app registered no routers at all, and the one route that
existed was a GET carrying a body with an UploadFile nested in a BaseModel.
"""

import json

import pytest

from tests.conftest import JOB, STRONG_RESUME, build_docx


class TestRouteIsRegistered:
    def test_screen_route_exists_as_post(self):
        from main import app

        paths = app.openapi()["paths"]
        assert "/api/resumes/screen" in paths
        assert "post" in paths["/api/resumes/screen"]

    def test_healthz(self, client):
        body = client.get("/healthz").json()
        assert body["status"] == "ok"


class TestScreeningResponses:
    def test_rejected_applicant_gets_analysis_and_coaching(self, post_resume, weak_pdf):
        response = post_resume(weak_pdf)
        assert response.status_code == 200

        body = response.json()
        assert body["qualified"] is False
        assert body["analysis"]["missing_required_skills"]
        assert body["coaching"] is not None
        assert body["coaching"]["skill_gaps"]
        assert body["coaching"]["learning_path"]
        assert body["coaching"]["resume_improvements"]

    def test_qualified_applicant_has_no_coaching(self, post_resume, strong_pdf):
        body = post_resume(strong_pdf).json()

        assert body["qualified"] is True
        assert body["coaching"] is None

    def test_resume_id_is_issued_and_unique(self, post_resume, weak_pdf):
        first = post_resume(weak_pdf).json()["resume_id"]
        second = post_resume(weak_pdf).json()["resume_id"]

        assert first and second and first != second

    def test_docx_accepted(self, post_resume, tmp_path):
        path = build_docx(tmp_path / "r.docx", STRONG_RESUME)

        assert post_resume(path, filename="r.docx").status_code == 200


class TestInputValidation:
    def test_unsupported_extension_rejected(self, client, tmp_path):
        path = tmp_path / "resume.txt"
        path.write_text("hello")

        with open(path, "rb") as handle:
            response = client.post(
                "/api/resumes/screen",
                files={"resume": ("resume.txt", handle, "text/plain")},
                data={"applicant": json.dumps({
                    "applicant_name": "A", "applicant_email": "a@e.com",
                    "job_applied_details": JOB,
                })},
            )

        assert response.status_code == 400

    def test_malformed_applicant_json(self, client, weak_pdf):
        with open(weak_pdf, "rb") as handle:
            response = client.post(
                "/api/resumes/screen",
                files={"resume": ("r.pdf", handle, "application/pdf")},
                data={"applicant": "{not json"},
            )

        assert response.status_code == 422

    def test_applicant_missing_required_fields(self, client, weak_pdf):
        with open(weak_pdf, "rb") as handle:
            response = client.post(
                "/api/resumes/screen",
                files={"resume": ("r.pdf", handle, "application/pdf")},
                data={"applicant": json.dumps({"applicant_name": "A"})},
            )

        assert response.status_code == 422

    def test_empty_file_rejected(self, client):
        response = client.post(
            "/api/resumes/screen",
            files={"resume": ("r.pdf", b"", "application/pdf")},
            data={"applicant": json.dumps({
                "applicant_name": "A", "applicant_email": "a@e.com",
                "job_applied_details": JOB,
            })},
        )

        assert response.status_code == 400

    def test_oversized_file_rejected(self, client, monkeypatch):
        from app.core.config import settings

        monkeypatch.setattr(settings, "max_resume_bytes", 10)

        response = client.post(
            "/api/resumes/screen",
            files={"resume": ("r.pdf", b"x" * 500, "application/pdf")},
            data={"applicant": json.dumps({
                "applicant_name": "A", "applicant_email": "a@e.com",
                "job_applied_details": JOB,
            })},
        )

        assert response.status_code == 400


class TestProviderErrorMapping:
    """A dead API key surfaced as an opaque 500 with no way to diagnose it."""

    @pytest.mark.parametrize(
        "exc_name,expected",
        [("AuthenticationError", 502), ("RateLimitError", 503), ("APIConnectionError", 503)],
    )
    def test_provider_failures_map_to_useful_status(
        self, client, weak_pdf, monkeypatch, exc_name, expected
    ):
        import groq

        import app.services.resume as service

        exc_type = getattr(groq, exc_name)

        async def boom(*args, **kwargs):
            raise _make_groq_error(exc_type)

        monkeypatch.setattr(service.resume_graph, "ainvoke", boom)

        with open(weak_pdf, "rb") as handle:
            response = client.post(
                "/api/resumes/screen",
                files={"resume": ("r.pdf", handle, "application/pdf")},
                data={"applicant": json.dumps({
                    "applicant_name": "A", "applicant_email": "a@e.com",
                    "job_applied_details": JOB,
                })},
            )

        assert response.status_code == expected
        assert "detail" in response.json()


class TestTempFileCleanup:
    """delete=False with no cleanup leaked a temp file per upload."""

    def test_temp_file_removed_even_when_graph_raises(self, client, weak_pdf, monkeypatch):
        import tempfile
        from pathlib import Path

        import app.services.resume as service

        async def boom(*args, **kwargs):
            raise RuntimeError("graph exploded")

        monkeypatch.setattr(service.resume_graph, "ainvoke", boom)

        before = set(Path(tempfile.gettempdir()).glob("tmp*.pdf"))

        with open(weak_pdf, "rb") as handle:
            client.post(
                "/api/resumes/screen",
                files={"resume": ("r.pdf", handle, "application/pdf")},
                data={"applicant": json.dumps({
                    "applicant_name": "A", "applicant_email": "a@e.com",
                    "job_applied_details": JOB,
                })},
            )

        assert set(Path(tempfile.gettempdir()).glob("tmp*.pdf")) - before == set()


def _make_groq_error(exc_type):
    """Build a groq SDK error without a live HTTP round-trip."""
    import httpx

    request = httpx.Request("POST", "https://api.groq.com/v1/chat")

    if exc_type.__name__ == "APIConnectionError":
        return exc_type(request=request)

    response = httpx.Response(
        401 if exc_type.__name__ == "AuthenticationError" else 429,
        request=request,
        json={"error": {"message": "test"}},
    )
    return exc_type(message="test", response=response, body=None)
