"""Shared fixtures.

Tests never call the real LLM unless marked `live`. The two agents are replaced
with deterministic stubs so the graph's routing and wiring can be asserted.
"""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.schemas.analyze_response import ResumeAnalyzeResponse
from app.schemas.coaching import CoachingPlan

JOB = {
    "job_id": "jsearch-001",
    "job_title": "Senior Backend Engineer",
    "employer_name": "Northwind Systems",
    "job_description": "Own the payments platform; design distributed services.",
    "employment_type": "FULLTIME",
    "job_city": "Singapore",
    "job_country": "SG",
    "experience_required": "5+ years backend engineering",
    "education_required": "Bachelor's in Computer Science",
    "required_skills": ["Python", "PostgreSQL", "Kubernetes", "AWS", "Distributed Systems"],
    "preferred_skills": ["Kafka", "Terraform", "gRPC"],
    "responsibilities": ["Design distributed backend services"],
    "qualifications": ["5+ years backend experience"],
    "apply_link": "https://example.com/apply/001",
}

WEAK_RESUME = [
    "Maria Santos",
    "Junior Web Developer",
    "SUMMARY",
    "Recent graduate with 8 months of internship experience.",
    "EXPERIENCE",
    "Web Development Intern, BrightPixel Studio (Jan 2024 - Aug 2024)",
    "- Worked on the company marketing website",
    "SKILLS",
    "HTML, CSS, JavaScript, WordPress",
]

STRONG_RESUME = [
    "Daniel Reyes",
    "Senior Backend Engineer",
    "SUMMARY",
    "Backend engineer with 8 years building distributed payment systems.",
    "EXPERIENCE",
    "Senior Backend Engineer, PayStream (2020 - Present)",
    "- Led migration of the payments monolith to Python services on Kubernetes",
    "SKILLS",
    "Python, PostgreSQL, Kubernetes, AWS, Distributed Systems, Kafka, Terraform, gRPC",
]


def build_pdf(path: Path, lines: list[str]) -> Path:
    """Write a minimal valid single-page PDF containing `lines`."""
    content = "BT /F1 10 Tf 40 750 Td 12 TL\n"
    for line in lines:
        esc = line.replace("\\", r"\\").replace("(", r"\(").replace(")", r"\)")
        content += f"({esc}) Tj T*\n"
    content += "ET"
    stream = content.encode("latin-1")

    objs = [
        b"<</Type/Catalog/Pages 2 0 R>>",
        b"<</Type/Pages/Kids[3 0 R]/Count 1>>",
        b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 612 792]"
        b"/Contents 4 0 R/Resources<</Font<</F1 5 0 R>>>>>>",
        b"<</Length " + str(len(stream)).encode() + b">>\nstream\n" + stream + b"\nendstream",
        b"<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>",
    ]

    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for index, body in enumerate(objs, start=1):
        offsets.append(len(out))
        out += f"{index} 0 obj\n".encode() + body + b"\nendobj\n"

    xref_at = len(out)
    out += f"xref\n0 {len(objs) + 1}\n".encode() + b"0000000000 65535 f \n"
    for offset in offsets:
        out += f"{offset:010d} 00000 n \n".encode()
    out += (
        f"trailer\n<</Size {len(objs) + 1}/Root 1 0 R>>\nstartxref\n{xref_at}\n".encode()
        + b"%%EOF\n"
    )
    path.write_bytes(bytes(out))
    return path


def build_docx(path: Path, lines: list[str], table: tuple[str, str] | None = None) -> Path:
    from docx import Document

    document = Document()
    for line in lines:
        document.add_paragraph(line)
    if table:
        cells = document.add_table(rows=1, cols=2).rows[0].cells
        cells[0].text, cells[1].text = table
    document.save(path)
    return path


def _analysis(qualified: bool) -> ResumeAnalyzeResponse:
    if qualified:
        return ResumeAnalyzeResponse(
            qualified=True, status="Qualified", overall_match_score=92,
            strengths=["8 years backend"], weaknesses=[],
            matched_skills=["Python", "Kubernetes", "AWS"],
            missing_required_skills=[], missing_preferred_skills=[],
            relevant_experience=["Payments migration"], missing_requirements=[],
            feedback="Strong match across every required qualification.",
        )
    return ResumeAnalyzeResponse(
        qualified=False, status="Not Qualified", overall_match_score=28,
        strengths=["Web fundamentals"],
        weaknesses=["8 months against a 5-year requirement"],
        matched_skills=[],
        missing_required_skills=["Python", "Kubernetes"],
        missing_preferred_skills=["Kafka"],
        relevant_experience=["Marketing site internship"],
        missing_requirements=["5+ years backend experience"],
        feedback="Not a match for a senior backend role.",
    )


COACHING = CoachingPlan(
    summary="Applying several years early for this role.",
    skill_gaps=[{
        "skill": "Python", "severity": "blocking",
        "how_to_close": "Build and ship a REST API with FastAPI and PostgreSQL.",
    }],
    resume_improvements=[{
        "section": "Experience",
        "issue": "Bullets describe duties, not outcomes.",
        "suggestion": "Restate the internship bullet as an outcome with [metric].",
    }],
    learning_path=[{"step": 1, "goal": "Become fluent in Python", "estimated_weeks": 10}],
    encouragement="A two-year path, not a dead end.",
)


class StubAgent:
    """Stands in for a create_agent() result: records calls, returns canned output."""

    def __init__(self, factory):
        self.factory = factory
        self.calls = 0
        self.prompts: list[str] = []

    def invoke(self, payload):
        self.calls += 1
        prompt = payload["messages"][0].content
        self.prompts.append(prompt)
        return {"structured_response": self.factory(prompt)}

    @property
    def last_prompt(self) -> str:
        return self.prompts[-1]


@pytest.fixture
def screener(monkeypatch):
    """Screening agent stub. Decides from the RESUME section only.

    The prompt also embeds the job description, which names the same
    technologies — matching the whole prompt would qualify everyone.
    """
    import app.graphs.resume.analyze_data as module

    def decide(prompt: str) -> ResumeAnalyzeResponse:
        resume_text = prompt.split("Resume:", 1)[1]
        return _analysis(qualified="Kubernetes" in resume_text)

    stub = StubAgent(decide)
    monkeypatch.setattr(module, "resume_analyzer_agent", stub)
    return stub


@pytest.fixture
def coach(monkeypatch):
    import app.graphs.resume.coaching_plan as module

    stub = StubAgent(lambda _prompt: COACHING)
    monkeypatch.setattr(module, "career_coach_agent", stub)
    return stub


@pytest.fixture
def client(screener, coach):
    from main import app

    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client


@pytest.fixture
def post_resume(client):
    """POST a resume file to the screening endpoint."""

    def _post(path: Path, filename: str | None = None, applicant: dict | None = None):
        payload = applicant if applicant is not None else {
            "applicant_name": "Test Applicant",
            "applicant_email": "test@example.com",
            "job_applied_details": JOB,
        }
        with open(path, "rb") as handle:
            return client.post(
                "/api/resumes/screen",
                files={"resume": (filename or path.name, handle, "application/octet-stream")},
                data={"applicant": json.dumps(payload)},
            )

    return _post


@pytest.fixture
def weak_pdf(tmp_path):
    return build_pdf(tmp_path / "weak.pdf", WEAK_RESUME)


@pytest.fixture
def strong_pdf(tmp_path):
    return build_pdf(tmp_path / "strong.pdf", STRONG_RESUME)
