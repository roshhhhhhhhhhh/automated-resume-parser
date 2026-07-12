# Automated Resume Parser

A production-ready Flask application that accepts PDF and DOCX resumes, extracts candidate information, and stores the parsed data in PostgreSQL.

## Features

- Upload PDF and DOCX resumes
- Extract candidate name, email, phone number, skills, education, and experience
- spaCy-based name detection with regex and section-based fallbacks
- PostgreSQL persistence through SQLAlchemy
- Search parsed resumes across candidate details and extracted content
- Responsive Bootstrap 5 interface with flash messages, cards, and tables
- Automatic table creation on application startup

## Requirements

- Python 3.11 or newer
- PostgreSQL
- pip

## Installation

Create and activate a virtual environment:

```bash
python -m venv venv
venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Install the recommended spaCy English model:

```bash
python -m spacy download en_core_web_sm
```

The parser will still run without this model by falling back to a blank English pipeline, but candidate-name detection is better with the model installed.

## PostgreSQL Setup

Create the database:

```sql
CREATE DATABASE resume_parser_db;
```

Ensure your PostgreSQL user has permission to connect to and create tables in this database.

## Environment Configuration

Copy the example environment file:

```bash
copy .env.example .env
```

Update `.env` with your actual PostgreSQL password and a strong secret key:

```env
DATABASE_URL=postgresql://postgres:YOUR_PASSWORD@localhost:5432/resume_parser_db
SECRET_KEY=change_this_secret
```

Credentials are read only from `.env`; they are not hardcoded in the application.

## Running the Application

Start the app:

```bash
python app.py
```

Open:

```text
http://127.0.0.1:5000
```

On startup, SQLAlchemy creates the required `resumes` table automatically if it does not already exist.

## Project Structure

```text
app.py
config.py
models.py
utils/parser.py
templates/
static/
uploads/
requirements.txt
.env.example
README.md
```

## Error Handling

The application handles unsupported file types, missing uploads, parser failures, and database errors with user-facing flash messages.
