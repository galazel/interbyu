"""Normalization ported from the frontend, plus the extraction it gained."""

from app.services.jobs.normalization import (
    extract_requirements,
    extract_salary_text,
    extract_skills,
    infer_experience_level,
    map_date_posted,
    map_employment_type,
    normalize_job,
)


class TestMappers:
    def test_date_posted_matches_previous_frontend_behaviour(self):
        assert map_date_posted("24h") == "today"
        assert map_date_posted("week") == "week"
        assert map_date_posted("month") == "month"
        assert map_date_posted(None) == "all"
        assert map_date_posted("nonsense") == "all"

    def test_employment_type_matches_previous_frontend_behaviour(self):
        assert map_employment_type("fulltime") == "FULLTIME"
        assert map_employment_type("parttime") == "PARTTIME"
        assert map_employment_type("contract") == "CONTRACTOR"
        assert map_employment_type("internship") == "INTERN"
        assert map_employment_type("") is None


class TestSalary:
    def test_provider_string_preferred(self):
        assert extract_salary_text({"job_salary_string": "$90k - $120k"}) == "$90k - $120k"

    def test_built_from_min_and_max(self):
        text = extract_salary_text({
            "job_min_salary": 90000, "job_max_salary": 120000,
            "job_salary_currency": "$", "job_salary_period": "YEAR",
        })
        assert text == "$90,000 - $120,000 / year"

    def test_mined_from_description(self):
        text = extract_salary_text({
            "job_description": "About us...\nSALARY RANGE: $70,000 - $95,000\nBenefits..."
        })
        assert text == "$70,000 - $95,000 / year"

    def test_absent_returns_none(self):
        assert extract_salary_text({"job_description": "No pay details here."}) is None


class TestSkillExtraction:
    def test_finds_taxonomy_skills(self):
        skills = extract_skills(
            "Senior Backend Engineer",
            "You will use Python, PostgreSQL and Kubernetes on AWS.",
        )
        assert {"Python", "PostgreSQL", "Kubernetes", "AWS"} <= set(skills)

    def test_respects_word_boundaries(self):
        """'R' must not match inside every capital R in the text."""
        skills = extract_skills("Great Role", "We are a Remarkable Retail company.")
        assert "R" not in skills

    def test_go_does_not_match_going(self):
        assert "Go" not in extract_skills("Engineer", "You will be going far here.")

    def test_case_insensitive_but_canonical_output(self):
        assert "JavaScript" in extract_skills("dev", "strong javascript skills")

    def test_empty_input(self):
        assert extract_skills(None, "") == []


class TestExperienceInference:
    def test_senior_from_title(self):
        assert infer_experience_level("Senior Backend Engineer", "") == "senior"

    def test_internship(self):
        assert infer_experience_level("Software Intern", "") == "internship"

    def test_entry_level(self):
        assert infer_experience_level("Developer", "Entry level position") == "entry"

    def test_specific_wins_over_generic(self):
        """A Senior title should not be downgraded by boilerplate elsewhere."""
        level = infer_experience_level(
            "Senior Engineer", "We also hire entry level candidates in other teams."
        )
        assert level == "senior"

    def test_unknown(self):
        assert infer_experience_level("Engineer", "Join our team.") is None


class TestRequirements:
    def test_bullets_extracted(self):
        items = extract_requirements(
            "Responsibilities:\n"
            "- Design distributed backend services at scale\n"
            "• Lead the payments migration effort\n"
            "- ok\n"
        )
        assert "Design distributed backend services at scale" in items
        assert "Lead the payments migration effort" in items
        # Too short to be a real requirement.
        assert "ok" not in items

    def test_no_description(self):
        assert extract_requirements(None) == []


class TestNormalizeJob:
    def test_maps_provider_payload(self):
        raw = {
            "job_id": "abc123",
            "job_title": "Senior Python Engineer",
            "employer_name": "Northwind",
            "employer_logo": "https://logo",
            "job_description": "Work with Python, Django and PostgreSQL on AWS.",
            "job_city": "Manila",
            "job_country": "PH",
            "job_is_remote": True,
            "job_employment_type": "FULLTIME",
            "job_apply_link": "https://employer.example/apply",
            "job_publisher": "LinkedIn",
            "job_posted_at_datetime_utc": "2026-08-01T10:00:00Z",
        }

        job = normalize_job(raw)

        assert job["external_job_id"] == "abc123"
        assert job["title"] == "Senior Python Engineer"
        assert job["company"] == "Northwind"
        assert job["is_remote"] is True
        assert job["experience_level"] == "senior"
        assert {"Python", "Django", "PostgreSQL", "AWS"} <= set(job["skills"])
        assert job["location"] == "Manila, PH"
        assert job["posted_at"] is not None
        # The real employer link must survive; it powers "Apply on {publisher}".
        assert job["source_url"] == "https://employer.example/apply"
        assert job["publisher"] == "LinkedIn"

    def test_missing_fields_do_not_crash(self):
        job = normalize_job({"job_id": "x"})

        assert job["title"] == "Untitled role"
        assert job["company"] == "Unknown company"
        assert job["skills"] == []
        assert job["source_url"] is None

    def test_raw_payload_retained(self):
        raw = {"job_id": "x", "unexpected_field": "kept"}
        assert normalize_job(raw)["raw"]["unexpected_field"] == "kept"
