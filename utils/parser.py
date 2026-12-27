import re
from pathlib import Path

import pdfplumber
import spacy
from docx import Document


class ParserError(Exception):
    pass


SKILL_KEYWORDS = {
    "python", "flask", "django", "fastapi", "sql", "postgresql", "mysql",
    "sqlite", "sqlalchemy", "javascript", "typescript", "react", "vue",
    "angular", "node", "html", "css", "bootstrap", "tailwind", "aws",
    "azure", "gcp", "docker", "kubernetes", "git", "linux", "pandas",
    "numpy", "scikit-learn", "tensorflow", "pytorch", "nlp", "spacy",
    "machine learning", "data analysis", "excel", "tableau", "power bi",
    "rest", "api", "microservices", "java", "spring", "c++", "c#",
}

SECTION_ALIASES = {
    "education": ("education", "academic background", "academics"),
    "experience": (
        "experience", "work experience", "professional experience",
        "employment history", "work history", "career history",
    ),
    "skills": ("skills", "technical skills", "core skills", "competencies"),
}

EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE_RE = re.compile(
    r"(?<!\d)(?:\+\d{1,3}[\s.-]?)?(?:\(?\d{2,5}\)?[\s.-]?)?\d{3,5}(?:[\s.-]?\d{2,5}){1,2}(?!\d)"
)


try:
    NLP = spacy.load("en_core_web_sm")
except OSError:
    NLP = spacy.blank("en")


def parse_resume(file_path: str | Path) -> dict[str, str]:
    path = Path(file_path)
    if not path.exists():
        raise ParserError("Uploaded file could not be found.")

    suffix = path.suffix.lower()
    if suffix == ".pdf":
        text = extract_pdf_text(path)
    elif suffix == ".docx":
        text = extract_docx_text(path)
    else:
        raise ParserError("Unsupported file type. Upload a PDF or DOCX resume.")

    text = normalize_text(text)
    if not text:
        raise ParserError("No readable text could be extracted from this resume.")

    return {
        "candidate_name": extract_name(text),
        "email": extract_email(text),
        "phone": extract_phone(text),
        "skills": extract_skills(text),
        "education": extract_section(text, "education"),
        "experience": extract_section(text, "experience"),
    }


def extract_pdf_text(path: Path) -> str:
    try:
        with pdfplumber.open(path) as pdf:
            return "\n".join(page.extract_text() or "" for page in pdf.pages)
    except Exception as exc:
        raise ParserError("Could not parse the PDF resume.") from exc


def extract_docx_text(path: Path) -> str:
    try:
        document = Document(path)
        paragraphs = [paragraph.text for paragraph in document.paragraphs]
        table_cells = [
            cell.text
            for table in document.tables
            for row in table.rows
            for cell in row.cells
        ]
        return "\n".join(paragraphs + table_cells)
    except Exception as exc:
        raise ParserError("Could not parse the DOCX resume.") from exc


def normalize_text(text: str) -> str:
    lines = [re.sub(r"\s+", " ", line).strip() for line in text.splitlines()]
    return "\n".join(line for line in lines if line)


def extract_name(text: str) -> str:
    doc = NLP(text[:1200])
    people = [ent.text.strip() for ent in doc.ents if ent.label_ == "PERSON"]
    if people:
        return clean_value(people[0])

    for line in text.splitlines()[:8]:
        if looks_like_name(line):
            return clean_value(line)

    return ""


def looks_like_name(line: str) -> bool:
    if not line or any(char.isdigit() for char in line):
        return False
    if EMAIL_RE.search(line) or PHONE_RE.search(line):
        return False
    words = line.split()
    return 2 <= len(words) <= 4 and all(word[:1].isupper() for word in words)


def extract_email(text: str) -> str:
    match = EMAIL_RE.search(text)
    return match.group(0) if match else ""


def extract_phone(text: str) -> str:
    for match in PHONE_RE.finditer(text):
        candidate = match.group(0).strip()
        digits = re.sub(r"\D", "", candidate)
        if 10 <= len(digits) <= 15:
            return candidate
    return ""


def extract_skills(text: str) -> str:
    lowered_text = text.lower()
    detected = {
        skill.title() if skill != "sql" else "SQL"
        for skill in SKILL_KEYWORDS
        if re.search(r"(?<!\w)" + re.escape(skill) + r"(?!\w)", lowered_text)
    }

    section = extract_section(text, "skills")
    if section:
        detected.update(split_skill_section(section))

    return ", ".join(sorted(detected))


def split_skill_section(section: str) -> set[str]:
    items = re.split(r"[,;|/•\n]", section)
    return {
        clean_value(item)
        for item in items
        if 2 <= len(clean_value(item)) <= 40 and not item.lower().startswith("skills")
    }


def extract_section(text: str, section_name: str) -> str:
    lines = text.splitlines()
    aliases = SECTION_ALIASES[section_name]
    start_index = None

    for index, line in enumerate(lines):
        if is_heading(line, aliases):
            start_index = index + 1
            break

    if start_index is None:
        return fallback_section(text, section_name)

    collected = []
    all_headings = tuple(alias for aliases_tuple in SECTION_ALIASES.values() for alias in aliases_tuple)
    for line in lines[start_index:]:
        if is_heading(line, all_headings):
            break
        collected.append(line)
        if len(" ".join(collected)) > 1200:
            break

    return clean_value("\n".join(collected))


def is_heading(line: str, aliases: tuple[str, ...]) -> bool:
    normalized = re.sub(r"[^a-z ]", "", line.lower()).strip()
    return normalized in aliases or any(normalized == alias for alias in aliases)


def fallback_section(text: str, section_name: str) -> str:
    if section_name == "education":
        patterns = [
            r"(?i).*(bachelor|master|ph\.?d|degree|university|college|institute|school).*",
        ]
    elif section_name == "experience":
        patterns = [
            r"(?i).*(engineer|developer|manager|analyst|consultant|intern|worked|experience).*",
        ]
    else:
        return ""

    matches = []
    for line in text.splitlines():
        if any(re.match(pattern, line) for pattern in patterns):
            matches.append(line)
        if len(matches) >= 8:
            break
    return clean_value("\n".join(matches))


def clean_value(value: str) -> str:
    return re.sub(r"\n{3,}", "\n\n", value).strip(" \t\r\n:-")
