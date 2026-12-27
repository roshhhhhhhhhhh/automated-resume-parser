# Automated Resume Parser

A Flask application that accepts PDF and DOCX resumes, extracts selected candidate details, and stores parsed records in PostgreSQL. It includes a small server-rendered dashboard for reviewing and searching records.

## Features

- Upload PDF and DOCX resumes (10 MB request limit).
- Extract candidate name, email, phone, skills, education, and experience using spaCy and text-based fallbacks.
- Store parsed fields in PostgreSQL through Flask-SQLAlchemy.
- Search stored records across candidate details and extracted sections.
- Use CSRF protection for form submissions.
- Keep uploaded files out of Git through `.gitignore`.

## Requirements

- Python 3.11 or newer
- PostgreSQL
- pip
- The spaCy `en_core_web_sm` model is recommended for improved name detection.

## Setup

Create and activate a virtual environment:

```bash
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
# macOS/Linux
source .venv/bin/activate
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
python -m spacy download en_core_web_sm
```

Create a PostgreSQL database, for example:

```sql
CREATE DATABASE resume_parser_db;
```

Copy `.env.example` to `.env` and set both values:

```env
DATABASE_URL=postgresql://postgres:YOUR_PASSWORD@localhost:5432/resume_parser_db
SECRET_KEY=replace_with_a_long_random_secret
```

Use a unique, randomly generated secret key. Do not commit `.env` or real credentials.

## Run

```bash
python app.py
```

Open http://127.0.0.1:5000.

The application creates its database table when the app starts. The configured database must be reachable before startup.

## Tests

Run the parser unit tests with:

```bash
python -m unittest discover -s tests -v
```

## Project structure

```text
app.py
config.py
models.py
utils/parser.py
templates/
static/
uploads/
tests/
requirements.txt
.env.example
README.md
```

## Important security and privacy limitations

This repository is a learning/demo application, **not a production-ready recruitment system**.

- There is no user authentication or role-based access control. Anyone who can reach the app can view and search stored candidate records.
- Resume data contains personal information. Run this application only in a trusted local environment unless access control, authorization, retention, and deployment security are added.
- CSRF protection is enabled for form submissions, but it does not replace authentication or authorization.
- The parser uses heuristics and may misidentify names, skills, education, or experience. Extracted information should be reviewed by a person.
- Uploaded resume files are retained after successful parsing in the local `uploads/` directory. Define a retention/deletion policy before using real candidate data.
- Scanned/image-only PDFs may not yield extractable text; OCR is not included.
- Database schema creation currently happens at application startup; a migration workflow is not configured.
