"""Seeded sample postings, used when the live provider cannot serve a request.

These are JSearch-shaped on purpose: they go through exactly the same
`normalize_job` path as real records, so nothing downstream — search, detail,
screening, interview — has a second code path for demo data.

Every sample id is prefixed `sample-`, and the provider reports itself as
`sample`, so demo postings are always distinguishable from live ones in the
database and in the API response.
"""

from datetime import datetime, timedelta, timezone
from typing import Any

SAMPLE_PROVIDER = "sample"

SAMPLE_JOBS: list[dict[str, Any]] = [
    {
        "job_id": "sample-be-001",
        "job_title": "Senior Backend Engineer",
        "employer_name": "Northwind Systems",
        "job_publisher": "Sample Data",
        "job_employment_type": "FULLTIME",
        "job_city": "Singapore",
        "job_country": "SG",
        "job_is_remote": False,
        "job_min_salary": 9000,
        "job_max_salary": 13000,
        "job_salary_currency": "SGD",
        "job_salary_period": "month",
        "job_apply_link": "https://example.com/apply/sample-be-001",
        "job_posted_at_datetime_utc": "2026-08-10T09:00:00Z",
        "job_description": (
            "Northwind Systems runs the payments platform behind several of the "
            "region's largest marketplaces. We are hiring a senior backend "
            "engineer to own payment orchestration end to end.\n\n"
            "What you will do:\n"
            "- Design and operate distributed Python services on Kubernetes\n"
            "- Own the correctness of money movement, including idempotency and reconciliation\n"
            "- Model transactional data in PostgreSQL and keep queries fast under load\n"
            "- Publish and consume domain events over Kafka\n"
            "- Mentor mid-level engineers through design review\n\n"
            "What we are looking for:\n"
            "- 5+ years building backend services in production\n"
            "- Strong Python and SQL; comfortable in a large existing codebase\n"
            "- Practical experience with AWS, Docker and Kubernetes\n"
            "- Has debugged a real distributed systems failure and can talk through it\n\n"
            "Nice to have: Kafka, Terraform, gRPC, prior fintech exposure.\n\n"
            "Bachelor's degree in Computer Science or equivalent experience."
        ),
    },
    {
        "job_id": "sample-fe-002",
        "job_title": "Frontend Engineer (React)",
        "employer_name": "Lumen Health",
        "job_publisher": "Sample Data",
        "job_employment_type": "FULLTIME",
        "job_city": "Manila",
        "job_country": "PH",
        "job_is_remote": True,
        "job_min_salary": 90000,
        "job_max_salary": 140000,
        "job_salary_currency": "PHP",
        "job_salary_period": "month",
        "job_apply_link": "https://example.com/apply/sample-fe-002",
        "job_posted_at_datetime_utc": "2026-08-13T02:30:00Z",
        "job_description": (
            "Lumen Health builds the patient portal used by clinics across "
            "Southeast Asia. We are looking for a frontend engineer who cares "
            "about accessibility as much as about shipping.\n\n"
            "What you will do:\n"
            "- Build patient-facing interfaces in React and TypeScript\n"
            "- Own component design and styling with Tailwind\n"
            "- Meet WCAG AA for every screen you ship\n"
            "- Write tests with Jest and Cypress\n"
            "- Work directly with designers in Figma\n\n"
            "What we are looking for:\n"
            "- 3+ years of React in production\n"
            "- Strong TypeScript, HTML and CSS fundamentals\n"
            "- Experience consuming REST and GraphQL APIs\n"
            "- Can explain a performance problem you found and fixed\n\n"
            "Remote-first within +/- 2 hours of GMT+8."
        ),
    },
    {
        "job_id": "sample-ds-003",
        "job_title": "Data Scientist, Risk",
        "employer_name": "Meridian Capital",
        "job_publisher": "Sample Data",
        "job_employment_type": "FULLTIME",
        "job_city": "Kuala Lumpur",
        "job_country": "MY",
        "job_is_remote": False,
        "job_min_salary": 12000,
        "job_max_salary": 17000,
        "job_salary_currency": "MYR",
        "job_salary_period": "month",
        "job_apply_link": "https://example.com/apply/sample-ds-003",
        "job_posted_at_datetime_utc": "2026-08-05T11:15:00Z",
        "job_description": (
            "Meridian Capital is building the models that decide who we lend to. "
            "You will own credit risk models from data to deployment.\n\n"
            "What you will do:\n"
            "- Build and validate credit risk models in Python\n"
            "- Work in Pandas, NumPy and scikit-learn day to day\n"
            "- Query large datasets in SQL and Spark\n"
            "- Defend model decisions to regulators and to the credit committee\n"
            "- Monitor live model drift and retrain on a schedule with Airflow\n\n"
            "What we are looking for:\n"
            "- 4+ years applied machine learning, ideally in lending or fraud\n"
            "- Strong grounding in Statistics; you can explain why a model is wrong\n"
            "- Python, SQL, scikit-learn; MLOps exposure welcome\n\n"
            "Master's degree preferred but not required."
        ),
    },
    {
        "job_id": "sample-jr-004",
        "job_title": "Junior Web Developer",
        "employer_name": "BrightPixel Studio",
        "job_publisher": "Sample Data",
        "job_employment_type": "FULLTIME",
        "job_city": "Cebu",
        "job_country": "PH",
        "job_is_remote": False,
        "job_min_salary": 25000,
        "job_max_salary": 38000,
        "job_salary_currency": "PHP",
        "job_salary_period": "month",
        "job_apply_link": "https://example.com/apply/sample-jr-004",
        "job_posted_at_datetime_utc": "2026-08-15T06:45:00Z",
        "job_description": (
            "BrightPixel Studio builds marketing sites and small web apps for "
            "local businesses. This is an entry level role and we expect to teach.\n\n"
            "What you will do:\n"
            "- Build responsive pages in HTML, CSS and JavaScript\n"
            "- Pick up React on the job\n"
            "- Maintain client sites and fix bugs reported by our support team\n"
            "- Use Git for everything\n\n"
            "What we are looking for:\n"
            "- Fresh graduate or up to 2 years of experience\n"
            "- Solid HTML, CSS and JavaScript fundamentals\n"
            "- A portfolio of anything you have actually built\n"
            "- Willingness to ask questions early\n\n"
            "No degree requirement. Show us your work."
        ),
    },
    {
        "job_id": "sample-de-005",
        "job_title": "DevOps Engineer",
        "employer_name": "Cirrus Logistics",
        "job_publisher": "Sample Data",
        "job_employment_type": "CONTRACTOR",
        "job_city": "Jakarta",
        "job_country": "ID",
        "job_is_remote": True,
        "job_min_salary": 4000,
        "job_max_salary": 6500,
        "job_salary_currency": "USD",
        "job_salary_period": "month",
        "job_apply_link": "https://example.com/apply/sample-de-005",
        "job_posted_at_datetime_utc": "2026-08-12T08:00:00Z",
        "job_description": (
            "Cirrus Logistics moves freight across the archipelago. Our platform "
            "is growing faster than our deployment process, and that is the "
            "problem we want you to solve.\n\n"
            "What you will do:\n"
            "- Own our CI/CD pipelines in GitHub Actions\n"
            "- Manage infrastructure as code with Terraform on AWS\n"
            "- Run and tune our Kubernetes clusters\n"
            "- Containerise legacy services with Docker\n"
            "- Set up meaningful alerting so we hear about outages before customers do\n\n"
            "What we are looking for:\n"
            "- 4+ years in DevOps or SRE\n"
            "- Deep AWS, Kubernetes, Terraform and Linux\n"
            "- Scripting in Python or Go\n\n"
            "12-month contract with intent to extend."
        ),
    },
    {
        "job_id": "sample-qa-006",
        "job_title": "QA Automation Engineer",
        "employer_name": "Northwind Systems",
        "job_publisher": "Sample Data",
        "job_employment_type": "FULLTIME",
        "job_city": "Singapore",
        "job_country": "SG",
        "job_is_remote": True,
        "job_min_salary": 5500,
        "job_max_salary": 8000,
        "job_salary_currency": "SGD",
        "job_salary_period": "month",
        "job_apply_link": "https://example.com/apply/sample-qa-006",
        "job_posted_at_datetime_utc": "2026-08-08T04:20:00Z",
        "job_description": (
            "You will own the automated test suite that gates every release of "
            "our payments platform.\n\n"
            "What you will do:\n"
            "- Build and maintain end-to-end suites in Selenium and Cypress\n"
            "- Write API-level tests in Python\n"
            "- Wire the suite into CI/CD so a red build blocks the deploy\n"
            "- Investigate flaky tests rather than retrying them\n\n"
            "What we are looking for:\n"
            "- 3+ years in test automation\n"
            "- Strong Python or JavaScript\n"
            "- Opinions about what should not be automated\n\n"
            "Mid level role with a clear path into platform engineering."
        ),
    },
    {
        "job_id": "sample-mob-007",
        "job_title": "Mobile Engineer (Kotlin)",
        "employer_name": "Tala Commerce",
        "job_publisher": "Sample Data",
        "job_employment_type": "FULLTIME",
        "job_city": "Bangkok",
        "job_country": "TH",
        "job_is_remote": False,
        "job_min_salary": 80000,
        "job_max_salary": 130000,
        "job_salary_currency": "THB",
        "job_salary_period": "month",
        "job_apply_link": "https://example.com/apply/sample-mob-007",
        "job_posted_at_datetime_utc": "2026-08-14T10:10:00Z",
        "job_description": (
            "Tala Commerce runs a shopping app used by two million people a month. "
            "You will own the Android client.\n\n"
            "What you will do:\n"
            "- Build features in Kotlin against a REST backend\n"
            "- Own app performance, startup time and crash rate\n"
            "- Work with the backend team on API design\n"
            "- Write tests that run on every commit\n\n"
            "What we are looking for:\n"
            "- 3+ years shipping Android apps\n"
            "- Strong Kotlin; Java experience welcome\n"
            "- Has owned a production app through a painful release\n\n"
            "Hybrid, three days in our Bangkok office."
        ),
    },
    {
        "job_id": "sample-int-008",
        "job_title": "Software Engineering Intern",
        "employer_name": "Lumen Health",
        "job_publisher": "Sample Data",
        "job_employment_type": "INTERN",
        "job_city": "Manila",
        "job_country": "PH",
        "job_is_remote": True,
        "job_apply_link": "https://example.com/apply/sample-int-008",
        "job_posted_at_datetime_utc": "2026-08-16T01:00:00Z",
        "job_description": (
            "A six-month internship on our platform team. You will ship real "
            "code to production, with review.\n\n"
            "What you will do:\n"
            "- Build small features in Python and React\n"
            "- Write tests for what you build\n"
            "- Use Git and take part in code review\n"
            "- Pair with a senior engineer weekly\n\n"
            "What we are looking for:\n"
            "- Currently studying Computer Science or equivalent\n"
            "- Any exposure to Python or JavaScript\n"
            "- Curiosity, and the habit of reading error messages\n\n"
            "Paid internship. No prior industry experience required."
        ),
    },
    {
        "job_id": "sample-web-009",
        "job_title": "Web Developer",
        "employer_name": "Coral Reef Digital",
        "job_publisher": "Sample Data",
        "job_employment_type": "FULLTIME",
        "job_city": "Cebu",
        "job_country": "PH",
        "job_is_remote": False,
        "job_min_salary": 45000,
        "job_max_salary": 70000,
        "job_salary_currency": "PHP",
        "job_salary_period": "month",
        "job_apply_link": "https://example.com/apply/sample-web-009",
        "job_posted_at_datetime_utc": "2026-08-14T03:15:00Z",
        "job_description": (
            "Coral Reef Digital builds ecommerce storefronts for retail brands "
            "across the Visayas. We need a web developer who can take a design "
            "file and turn it into a fast, working store.\n\n"
            "What you will do:\n"
            "- Build storefronts in JavaScript, HTML and CSS\n"
            "- Integrate payment and shipping APIs\n"
            "- Keep Lighthouse performance scores above 90\n"
            "- Fix bugs reported by client support\n"
            "- Use Git for all work\n\n"
            "What we are looking for:\n"
            "- 2+ years building websites professionally\n"
            "- Confident JavaScript, HTML and CSS\n"
            "- Some React or Vue exposure\n"
            "- Can explain how you made a slow page fast\n\n"
            "Nice to have: Shopify, WordPress, Tailwind."
        ),
    },
    {
        "job_id": "sample-full-010",
        "job_title": "Full Stack Developer",
        "employer_name": "Northwind Systems",
        "job_publisher": "Sample Data",
        "job_employment_type": "FULLTIME",
        "job_city": "Manila",
        "job_country": "PH",
        "job_is_remote": True,
        "job_min_salary": 110000,
        "job_max_salary": 170000,
        "job_salary_currency": "PHP",
        "job_salary_period": "month",
        "job_apply_link": "https://example.com/apply/sample-full-010",
        "job_posted_at_datetime_utc": "2026-08-12T07:45:00Z",
        "job_description": (
            "Own features end to end, from the database migration to the "
            "button the customer clicks.\n\n"
            "What you will do:\n"
            "- Build APIs in Python with FastAPI\n"
            "- Build the interfaces that consume them in React and TypeScript\n"
            "- Design PostgreSQL schemas and write the migrations\n"
            "- Deploy with Docker and GitHub Actions\n\n"
            "What we are looking for:\n"
            "- 3+ years across both backend and frontend\n"
            "- Strong SQL; you can read a query plan\n"
            "- Comfortable owning a feature without a spec for every detail\n\n"
            "Nice to have: AWS, Redis, Celery."
        ),
    },
    {
        "job_id": "sample-ui-011",
        "job_title": "UI/UX Designer",
        "employer_name": "Lumen Health",
        "job_publisher": "Sample Data",
        "job_employment_type": "FULLTIME",
        "job_city": "Manila",
        "job_country": "PH",
        "job_is_remote": True,
        "job_min_salary": 70000,
        "job_max_salary": 110000,
        "job_salary_currency": "PHP",
        "job_salary_period": "month",
        "job_apply_link": "https://example.com/apply/sample-ui-011",
        "job_posted_at_datetime_utc": "2026-08-15T05:20:00Z",
        "job_description": (
            "Design the screens clinicians use during a consultation, where a "
            "confusing layout costs someone their appointment slot.\n\n"
            "What you will do:\n"
            "- Run discovery interviews with clinic staff\n"
            "- Produce wireframes and high-fidelity designs in Figma\n"
            "- Maintain and extend our design system\n"
            "- Test designs with real users before handoff\n\n"
            "What we are looking for:\n"
            "- 3+ years designing web applications\n"
            "- A portfolio showing your process, not only final screens\n"
            "- Working knowledge of WCAG accessibility requirements\n\n"
            "Nice to have: front-end HTML and CSS, prototyping in code."
        ),
    },
    {
        "job_id": "sample-de-012",
        "job_title": "Data Engineer",
        "employer_name": "Northwind Systems",
        "job_publisher": "Sample Data",
        "job_employment_type": "FULLTIME",
        "job_city": "Singapore",
        "job_country": "SG",
        "job_is_remote": False,
        "job_min_salary": 8000,
        "job_max_salary": 12000,
        "job_salary_currency": "SGD",
        "job_salary_period": "month",
        "job_apply_link": "https://example.com/apply/sample-de-012",
        "job_posted_at_datetime_utc": "2026-08-11T08:00:00Z",
        "job_description": (
            "Build the pipelines the analytics and risk teams depend on.\n\n"
            "What you will do:\n"
            "- Build batch and streaming pipelines in Python\n"
            "- Model the warehouse in SQL with dbt\n"
            "- Orchestrate jobs with Airflow\n"
            "- Own data quality checks and the alerts on them\n\n"
            "What we are looking for:\n"
            "- 3+ years in a data engineering role\n"
            "- Strong SQL and Python\n"
            "- Experience with Spark or Kafka\n"
            "- Has fixed a pipeline that broke silently\n\n"
            "Nice to have: Snowflake, Terraform, AWS."
        ),
    },
    {
        "job_id": "sample-pm-013",
        "job_title": "Technical Product Manager",
        "employer_name": "Coral Reef Digital",
        "job_publisher": "Sample Data",
        "job_employment_type": "FULLTIME",
        "job_city": "Cebu",
        "job_country": "PH",
        "job_is_remote": True,
        "job_min_salary": 100000,
        "job_max_salary": 150000,
        "job_salary_currency": "PHP",
        "job_salary_period": "month",
        "job_apply_link": "https://example.com/apply/sample-pm-013",
        "job_posted_at_datetime_utc": "2026-08-13T09:30:00Z",
        "job_description": (
            "Own a product area and the decisions that come with it.\n\n"
            "What you will do:\n"
            "- Talk to customers weekly and write down what you learn\n"
            "- Turn findings into a roadmap engineering can act on\n"
            "- Write specifications precise enough to build from\n"
            "- Define success metrics before launch, not after\n\n"
            "What we are looking for:\n"
            "- 4+ years in product management on a technical product\n"
            "- Can read an API contract and ask the right questions\n"
            "- Comfortable saying no with a reason\n\n"
            "Nice to have: SQL, prior engineering experience."
        ),
    },
    {
        "job_id": "sample-sec-014",
        "job_title": "Security Engineer",
        "employer_name": "Northwind Systems",
        "job_publisher": "Sample Data",
        "job_employment_type": "FULLTIME",
        "job_city": "Singapore",
        "job_country": "SG",
        "job_is_remote": True,
        "job_min_salary": 9500,
        "job_max_salary": 14000,
        "job_salary_currency": "SGD",
        "job_salary_period": "month",
        "job_apply_link": "https://example.com/apply/sample-sec-014",
        "job_posted_at_datetime_utc": "2026-08-09T10:10:00Z",
        "job_description": (
            "Keep a payments platform defensible, and prove it.\n\n"
            "What you will do:\n"
            "- Threat model new services before they ship\n"
            "- Review code for authentication and authorisation flaws\n"
            "- Run and triage automated security scanning\n"
            "- Lead incident response when something does happen\n\n"
            "What we are looking for:\n"
            "- 4+ years in application or cloud security\n"
            "- Deep understanding of OAuth, JWT and session handling\n"
            "- Can read Python and explain what an exploit does\n\n"
            "Nice to have: AWS security tooling, OSCP, prior fintech."
        ),
    },
    {
        "job_id": "sample-ml-015",
        "job_title": "Machine Learning Engineer",
        "employer_name": "Lumen Health",
        "job_publisher": "Sample Data",
        "job_employment_type": "FULLTIME",
        "job_city": "Manila",
        "job_country": "PH",
        "job_is_remote": True,
        "job_min_salary": 130000,
        "job_max_salary": 200000,
        "job_salary_currency": "PHP",
        "job_salary_period": "month",
        "job_apply_link": "https://example.com/apply/sample-ml-015",
        "job_posted_at_datetime_utc": "2026-08-14T11:00:00Z",
        "job_description": (
            "Take models from a notebook to something clinicians rely on.\n\n"
            "What you will do:\n"
            "- Train and evaluate models in Python with PyTorch\n"
            "- Serve them behind APIs with sensible latency budgets\n"
            "- Build the monitoring that catches drift\n"
            "- Work with clinicians to define what 'correct' means\n\n"
            "What we are looking for:\n"
            "- 3+ years shipping ML into production, not only research\n"
            "- Strong Python and SQL\n"
            "- Can explain why a model that scored well still failed\n\n"
            "Nice to have: MLflow, Docker, healthcare data experience."
        ),
    },
    {
        "job_id": "sample-sup-016",
        "job_title": "Technical Support Engineer",
        "employer_name": "Coral Reef Digital",
        "job_publisher": "Sample Data",
        "job_employment_type": "PARTTIME",
        "job_city": "Cebu",
        "job_country": "PH",
        "job_is_remote": False,
        "job_min_salary": 30000,
        "job_max_salary": 45000,
        "job_salary_currency": "PHP",
        "job_salary_period": "month",
        "job_apply_link": "https://example.com/apply/sample-sup-016",
        "job_posted_at_datetime_utc": "2026-08-16T04:00:00Z",
        "job_description": (
            "Be the person who actually resolves the ticket.\n\n"
            "What you will do:\n"
            "- Diagnose issues reported by client teams\n"
            "- Reproduce bugs and write them up for engineering\n"
            "- Query the database in SQL to confirm what happened\n"
            "- Write help documentation as you go\n\n"
            "What we are looking for:\n"
            "- 1+ year in technical support or QA\n"
            "- Basic SQL and comfort reading logs\n"
            "- Writes clearly under time pressure\n\n"
            "Nice to have: JavaScript, HTML, CSS."
        ),
    },
    {
        "job_id": "sample-cloud-017",
        "job_title": "Cloud Infrastructure Engineer",
        "employer_name": "Northwind Systems",
        "job_publisher": "Sample Data",
        "job_employment_type": "CONTRACTOR",
        "job_city": "Singapore",
        "job_country": "SG",
        "job_is_remote": True,
        "job_min_salary": 7000,
        "job_max_salary": 11000,
        "job_salary_currency": "SGD",
        "job_salary_period": "month",
        "job_apply_link": "https://example.com/apply/sample-cloud-017",
        "job_posted_at_datetime_utc": "2026-08-10T12:00:00Z",
        "job_description": (
            "A twelve-month contract to move a monolith onto managed services.\n\n"
            "What you will do:\n"
            "- Write and review Terraform for AWS\n"
            "- Run workloads on Kubernetes and keep them cheap\n"
            "- Build CI/CD pipelines other teams can read\n"
            "- Set up observability so failures are visible\n\n"
            "What we are looking for:\n"
            "- 4+ years in infrastructure or platform work\n"
            "- Strong AWS, Terraform and Docker\n"
            "- Comfortable being on call during the migration\n\n"
            "Nice to have: Kubernetes certification, Python scripting."
        ),
    },
    {
        "job_id": "sample-ba-018",
        "job_title": "Associate Business Analyst",
        "employer_name": "Lumen Health",
        "job_publisher": "Sample Data",
        "job_employment_type": "FULLTIME",
        "job_city": "Manila",
        "job_country": "PH",
        "job_is_remote": False,
        "job_min_salary": 55000,
        "job_max_salary": 85000,
        "job_salary_currency": "PHP",
        "job_salary_period": "month",
        "job_apply_link": "https://example.com/apply/sample-ba-018",
        "job_posted_at_datetime_utc": "2026-08-15T08:40:00Z",
        "job_description": (
            "Sit between clinic operations and the engineering team, and make "
            "sure neither is guessing what the other meant.\n\n"
            "What you will do:\n"
            "- Map existing clinic workflows and find where they break\n"
            "- Write requirements engineering can estimate\n"
            "- Build reports in SQL and present what they show\n"
            "- Run user acceptance testing before release\n\n"
            "What we are looking for:\n"
            "- 2+ years as a business or systems analyst\n"
            "- Working SQL and confident spreadsheet modelling\n"
            "- Can explain a technical constraint to a non-technical audience\n\n"
            "Nice to have: healthcare operations, Power BI."
        ),
    },
    {
        "job_id": "sample-jr-019",
        "job_title": "Junior Frontend Developer",
        "employer_name": "Coral Reef Digital",
        "job_publisher": "Sample Data",
        "job_employment_type": "FULLTIME",
        "job_city": "Cebu",
        "job_country": "PH",
        "job_is_remote": True,
        "job_min_salary": 28000,
        "job_max_salary": 42000,
        "job_salary_currency": "PHP",
        "job_salary_period": "month",
        "job_apply_link": "https://example.com/apply/sample-jr-019",
        "job_posted_at_datetime_utc": "2026-08-17T02:00:00Z",
        "job_description": (
            "An entry level frontend role where you will be taught, not thrown "
            "in.\n\n"
            "What you will do:\n"
            "- Build components in React and TypeScript\n"
            "- Style with CSS and Tailwind\n"
            "- Fix accessibility issues found in review\n"
            "- Use Git daily and take part in code review\n\n"
            "What we are looking for:\n"
            "- Fresh graduate or up to 2 years of experience\n"
            "- Solid HTML, CSS and JavaScript fundamentals\n"
            "- Some React exposure, from work or projects\n"
            "- A portfolio of anything you have actually built\n\n"
            "Nice to have: TypeScript, Figma literacy."
        ),
    },
    {
        "job_id": "sample-sre-020",
        "job_title": "Site Reliability Engineer",
        "employer_name": "Northwind Systems",
        "job_publisher": "Sample Data",
        "job_employment_type": "FULLTIME",
        "job_city": "Singapore",
        "job_country": "SG",
        "job_is_remote": True,
        "job_min_salary": 10000,
        "job_max_salary": 15000,
        "job_salary_currency": "SGD",
        "job_salary_period": "month",
        "job_apply_link": "https://example.com/apply/sample-sre-020",
        "job_posted_at_datetime_utc": "2026-08-08T06:30:00Z",
        "job_description": (
            "Own the reliability of a platform that moves money every second.\n\n"
            "What you will do:\n"
            "- Define SLOs with the teams that own each service\n"
            "- Build observability with Prometheus and Grafana\n"
            "- Automate away the toil you find on call\n"
            "- Run blameless incident reviews and land the follow-ups\n\n"
            "What we are looking for:\n"
            "- 4+ years in SRE, platform or infrastructure work\n"
            "- Strong Linux, Kubernetes and Python or Go\n"
            "- Has led an incident and can describe what went wrong\n\n"
            "Nice to have: Terraform, Kafka, chaos testing."
        ),
    },
]


def _haystack(job: dict[str, Any]) -> str:
    return " ".join(
        str(job.get(field) or "")
        for field in ("job_title", "employer_name", "job_description", "job_city", "job_country")
    ).lower()


def _matches_filters(job: dict[str, Any], query) -> bool:
    """Structural filters — the ones the candidate ticked on purpose."""
    if query.location and query.location.lower() not in _haystack(job):
        return False

    if query.country and (job.get("job_country") or "").lower() != query.country.lower():
        return False

    if query.remote_only and not job.get("job_is_remote"):
        return False

    if query.employment_type:
        from app.services.jobs.normalization import map_employment_type

        wanted = map_employment_type(query.employment_type)
        if wanted and job.get("job_employment_type") != wanted:
            return False

    if query.salary_min and (job.get("job_max_salary") or 0) < query.salary_min:
        return False

    if query.experience:
        from app.services.jobs.normalization import infer_experience_level

        # Derived the same way the API derives the level it displays, so the
        # filter can never disagree with the badge shown on the card.
        level = infer_experience_level(
            job.get("job_title"), job.get("job_description")
        )
        if level != query.experience:
            return False

    if query.date_posted:
        from app.services.jobs.normalization import map_date_posted

        window = map_date_posted(query.date_posted)
        if window != "all":
            posted = _posted_at(job)
            if posted is None:
                return False
            age = datetime.now(timezone.utc) - posted
            limit = {"today": 1, "week": 7, "month": 31}.get(window)
            if limit is not None and age > timedelta(days=limit):
                return False

    return True


def _posted_at(job: dict[str, Any]) -> datetime | None:
    raw = job.get("job_posted_at_datetime_utc")
    if not raw:
        return None
    try:
        return datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
    except ValueError:
        return None


def _matches_text(job: dict[str, Any], query) -> bool:
    """Free-text term. Deliberately simple substring matching."""
    terms = [term for term in (query.q or "").lower().split() if len(term) > 2]
    if not terms:
        return True
    return any(term in _haystack(job) for term in terms)


def search_samples(query) -> list[dict[str, Any]]:
    # Page 1 holds everything; later pages are legitimately empty.
    if query.page != 1:
        return []

    eligible = [job for job in SAMPLE_JOBS if _matches_filters(job, query)]
    matches = [job for job in eligible if _matches_text(job, query)]

    # A blank demo reads as broken software, so an unmatched search term relaxes
    # to the rest of the catalogue. Ticked filters are never relaxed — showing a
    # non-remote job to someone who asked for remote only is a wrong answer, not
    # a generous one.
    return matches or eligible


def fetch_sample(external_job_id: str) -> dict[str, Any] | None:
    return next(
        (job for job in SAMPLE_JOBS if job["job_id"] == external_job_id),
        None,
    )
