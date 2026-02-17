# resume_optimizer/utils.py

from pdfminer.high_level import extract_text as extract_pdf_text
from docx import Document
import os
import io
from pdfminer.high_level import extract_text as extract_pdf_text
from docx import Document
import os
from io import BytesIO
# resume_optimizer/utils.py
# resume_optimizer/utils.py
from pdfminer.high_level import extract_text as extract_pdf_text
from docx import Document
from io import BytesIO

def extract_resume_text(file_obj):
    """
    Extract text from a PDF or DOCX file.
    Accepts: Django FieldFile or file-like object
    """
    # If it's a Django FieldFile, get the underlying file
    if hasattr(file_obj, 'open'):
        file_obj.open('rb')
        file_content = file_obj.read()
        file_obj.close()
    elif isinstance(file_obj, bytes):
        file_content = file_obj
    else:
        raise ValueError(f"Unsupported file input type: {type(file_obj)}")

    # Use BytesIO for docx/pdf
    file_stream = BytesIO(file_content)

    # Determine type
    name = getattr(file_obj, 'name', '') or ''
    if name.lower().endswith(".pdf"):
        text = extract_pdf_text(file_stream)
    elif name.lower().endswith(".docx"):
        doc = Document(file_stream)
        text = "\n".join([p.text for p in doc.paragraphs])
    else:
        # fallback to utf-8 decode
        try:
            text = file_content.decode("utf-8")
        except UnicodeDecodeError:
            raise ValueError("Unsupported file encoding or format")

    return text


def basic_resume_score(text):
    """
    Basic scoring: checks for sections and skills
    """
    score = 50  # base score
    suggestions = []

    required_sections = ["education", "experience", "skills", "projects"]
    text_lower = text.lower()

    for section in required_sections:
        if section in text_lower:
            score += 10
        else:
            suggestions.append(f"Add {section.capitalize()} section.")

    # simple skill check
    keywords = ["python", "django", "react", "sql", "javascript"]
    missing_skills = [k for k in keywords if k not in text_lower]
    if missing_skills:
        suggestions.append(f"Include keywords/skills: {', '.join(missing_skills)}")
    else:
        score += 10

    score = min(score, 100)
    return score, suggestions
