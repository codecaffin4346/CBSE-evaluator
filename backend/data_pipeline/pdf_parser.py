"""
NCERT PDF Parser
================
Extracts text content from downloaded NCERT PDFs, splits by chapter sections,
and identifies key components: definitions, formulas, diagrams, and exercise questions.

Usage:
    python pdf_parser.py --input ncert_raw/ --output ncert_parsed/
"""

import os
import re
import json
import argparse
import fitz  # PyMuPDF
from tqdm import tqdm


def extract_text_from_pdf(pdf_path):
    """Extract all text from a PDF file using PyMuPDF."""
    try:
        doc = fitz.open(pdf_path)
        pages = []
        for page_num, page in enumerate(doc):
            text = page.get_text("text")
            if text.strip():
                pages.append({
                    "page_num": page_num + 1,
                    "text": text.strip()
                })
        doc.close()
        return pages
    except Exception as e:
        print(f"  [!] Error reading {pdf_path}: {e}")
        return []


def identify_sections(full_text):
    """Split chapter text into logical sections (topics, subtopics)."""
    # Common NCERT section patterns
    section_patterns = [
        r'^(\d+\.\d+)\s+(.+)$',           # 1.1 Introduction
        r'^(\d+\.\d+\.\d+)\s+(.+)$',      # 1.1.1 Subsection
        r'^(Chapter\s+\d+)\s*[:\-]?\s*(.+)$',  # Chapter 1: Title
        r'^(EXERCISES?)$',                  # EXERCISES section
        r'^(SUMMARY)$',                     # SUMMARY section
        r'^(POINTS TO PONDER)$',            # POINTS TO PONDER
    ]

    sections = []
    current_section = {"title": "Introduction", "content": []}

    for line in full_text.split("\n"):
        matched = False
        for pattern in section_patterns:
            match = re.match(pattern, line.strip(), re.IGNORECASE)
            if match:
                if current_section["content"]:
                    sections.append(current_section)
                current_section = {
                    "title": line.strip(),
                    "content": []
                }
                matched = True
                break
        if not matched and line.strip():
            current_section["content"].append(line.strip())

    if current_section["content"]:
        sections.append(current_section)

    return sections


def extract_questions(sections):
    """Extract exercise questions from the chapter."""
    questions = []
    in_exercise = False

    for section in sections:
        if any(kw in section["title"].upper() for kw in ["EXERCISE", "QUESTION", "IN-TEXT"]):
            in_exercise = True

        if in_exercise:
            full_text = " ".join(section["content"])
            # Match numbered questions: 1., 2., Q1., etc.
            q_matches = re.split(r'(?:^|\n)\s*(?:Q?\s*)?(\d+)\.\s+', full_text)
            for i in range(1, len(q_matches), 2):
                q_num = q_matches[i]
                q_text = q_matches[i + 1].strip() if i + 1 < len(q_matches) else ""
                if q_text and len(q_text) > 10:  # Filter noise
                    questions.append({
                        "question_number": int(q_num),
                        "question_text": q_text[:500],  # Cap length
                    })

    return questions


def extract_key_concepts(sections):
    """Extract definitions, formulas, and key terms from content sections."""
    concepts = []

    for section in sections:
        content = " ".join(section["content"])

        # Find definitions (sentences with "is defined as", "refers to", etc.)
        def_patterns = [
            r'([A-Z][^.]*(?:is defined as|refers to|is called|is the)[^.]+\.)',
            r'([A-Z][^.]*(?:can be defined|is known as|means)[^.]+\.)',
        ]
        for pattern in def_patterns:
            for match in re.finditer(pattern, content):
                concepts.append({
                    "type": "definition",
                    "text": match.group(1).strip(),
                    "section": section["title"]
                })

        # Find formulas (lines with = sign and mathematical symbols)
        formula_lines = re.findall(r'([^\n]*[=∝∞∑∫][^\n]*)', content)
        for formula in formula_lines:
            if len(formula.strip()) > 5:
                concepts.append({
                    "type": "formula",
                    "text": formula.strip(),
                    "section": section["title"]
                })

    return concepts


def parse_chapter(pdf_path):
    """Parse a single NCERT chapter PDF into structured data."""
    pages = extract_text_from_pdf(pdf_path)
    if not pages:
        return None

    full_text = "\n".join(p["text"] for p in pages)
    sections = identify_sections(full_text)
    questions = extract_questions(sections)
    concepts = extract_key_concepts(sections)

    return {
        "source_file": os.path.basename(pdf_path),
        "total_pages": len(pages),
        "sections": [
            {"title": s["title"], "content": " ".join(s["content"])[:2000]}
            for s in sections
        ],
        "questions": questions,
        "key_concepts": concepts,
        "raw_text_preview": full_text[:3000],  # First 3000 chars for reference
    }


def parse_all(input_dir, output_dir):
    """Parse all downloaded NCERT PDFs."""
    os.makedirs(output_dir, exist_ok=True)
    stats = {"grades": 0, "subjects": 0, "chapters": 0, "questions": 0}

    for grade_dir in sorted(os.listdir(input_dir)):
        grade_path = os.path.join(input_dir, grade_dir)
        if not os.path.isdir(grade_path):
            continue

        stats["grades"] += 1
        print(f"\n📚 {grade_dir}")

        for subject_dir in sorted(os.listdir(grade_path)):
            subject_path = os.path.join(grade_path, subject_dir)
            if not os.path.isdir(subject_path):
                continue

            stats["subjects"] += 1
            pdfs = [f for f in os.listdir(subject_path) if f.endswith(".pdf")]
            print(f"   📘 {subject_dir}: {len(pdfs)} chapter(s)")

            subject_data = []
            for pdf_file in tqdm(pdfs, desc=f"   Parsing", leave=False):
                pdf_path = os.path.join(subject_path, pdf_file)
                chapter_data = parse_chapter(pdf_path)
                if chapter_data:
                    subject_data.append(chapter_data)
                    stats["chapters"] += 1
                    stats["questions"] += len(chapter_data.get("questions", []))

            # Save parsed data
            out_path = os.path.join(output_dir, grade_dir, f"{subject_dir}.json")
            os.makedirs(os.path.dirname(out_path), exist_ok=True)
            with open(out_path, "w", encoding="utf-8") as f:
                json.dump(subject_data, f, indent=2, ensure_ascii=False)

    print(f"\n{'='*50}")
    print(f"  Parsing complete!")
    print(f"  Grades: {stats['grades']}, Subjects: {stats['subjects']}")
    print(f"  Chapters: {stats['chapters']}, Questions: {stats['questions']}")
    print(f"  Output: {output_dir}")


def main():
    parser = argparse.ArgumentParser(description="NCERT PDF Parser")
    parser.add_argument("--input", default=os.path.join(os.path.dirname(__file__), "ncert_raw"),
                        help="Directory with downloaded NCERT PDFs")
    parser.add_argument("--output", default=os.path.join(os.path.dirname(__file__), "ncert_parsed"),
                        help="Output directory for parsed JSON files")
    args = parser.parse_args()
    parse_all(args.input, args.output)


if __name__ == "__main__":
    main()
