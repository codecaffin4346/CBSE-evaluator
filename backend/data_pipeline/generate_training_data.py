"""
Training Data Generator
=======================
Takes parsed NCERT content and generates JSONL training data for fine-tuning.

For each NCERT question, it uses Gemini API to generate:
  1. An ideal CBSE-standard answer
  2. A marking scheme (step-wise)
  3. Sample student answers at different quality levels (Perfect, Partial, Wrong)
  4. Expected marks for each sample

Usage:
    python generate_training_data.py --input ncert_parsed/ --output training_data/
    python generate_training_data.py --input ncert_parsed/ --grade 10 --subject Science
"""

import os
import re
import json
import time
import argparse
from dotenv import load_dotenv

load_dotenv()

try:
    import google.generativeai as genai
    api_key = os.getenv("GOOGLE_API_KEY")
    if api_key:
        genai.configure(api_key=api_key)
        MODEL = genai.GenerativeModel("gemini-1.5-flash")
    else:
        MODEL = None
        print("[!] No GOOGLE_API_KEY found. Set it in .env file.")
except ImportError:
    MODEL = None
    print("[!] google-generativeai not installed.")


SYSTEM_PROMPT = """You are an expert NCERT/CBSE curriculum designer. Given a question from an NCERT textbook, generate:

1. **ideal_answer**: The perfect CBSE-standard answer (what would get full marks).
2. **marking_scheme**: Step-by-step criteria with marks for each step. Total marks should be {total_marks}.
3. **keywords**: Essential keywords that MUST appear for full marks.
4. **sample_evaluations**: Generate 3 student answer samples:
   - **perfect**: A near-perfect answer (should get 90-100% marks)
   - **partial**: A decent but incomplete answer (should get 40-70% marks)
   - **weak**: A poor/wrong answer (should get 0-30% marks)
   For each, provide the answer text and expected marks.

Context from the chapter:
{chapter_context}

Question: {question}
Grade: {grade}, Subject: {subject}

Respond ONLY with valid JSON in this exact format:
{{
  "ideal_answer": "...",
  "marking_scheme": {{
    "total_marks": {total_marks},
    "steps": [
      {{"criteria": "...", "marks": N}},
      ...
    ]
  }},
  "keywords": ["word1", "word2", ...],
  "sample_evaluations": [
    {{
      "quality": "perfect",
      "student_answer": "...",
      "expected_marks": N,
      "expected_feedback": "..."
    }},
    {{
      "quality": "partial",
      "student_answer": "...",
      "expected_marks": N,
      "expected_feedback": "..."
    }},
    {{
      "quality": "weak",
      "student_answer": "...",
      "expected_marks": N,
      "expected_feedback": "..."
    }}
  ]
}}"""


def determine_marks(question_text):
    """Estimate marks based on question type."""
    q_lower = question_text.lower()
    if any(kw in q_lower for kw in ["define", "what is", "name", "state"]):
        return 2
    elif any(kw in q_lower for kw in ["explain", "describe", "differentiate", "distinguish"]):
        return 3
    elif any(kw in q_lower for kw in ["derive", "prove", "discuss", "elaborate", "draw"]):
        return 5
    elif any(kw in q_lower for kw in ["solve", "calculate", "find"]):
        return 4
    else:
        return 3  # Default


def generate_training_pair(grade, subject, question, chapter_context):
    """Use Gemini to generate a complete training pair for a single question."""
    if not MODEL:
        return None

    total_marks = determine_marks(question)

    prompt = SYSTEM_PROMPT.format(
        total_marks=total_marks,
        chapter_context=chapter_context[:3000],  # Cap context
        question=question,
        grade=grade,
        subject=subject,
    )

    try:
        response = MODEL.generate_content(prompt)
        text = response.text.strip()
        # Clean markdown fences if present
        text = re.sub(r'^```json\s*', '', text)
        text = re.sub(r'\s*```$', '', text)
        data = json.loads(text)
        return data
    except Exception as e:
        print(f"    [!] Generation failed for: {question[:50]}... → {e}")
        return None


def question_to_jsonl_lines(grade, subject, question_text, generated_data):
    """Convert a generated training pair into JSONL lines for fine-tuning."""
    lines = []

    if not generated_data or "sample_evaluations" not in generated_data:
        return lines

    marking_scheme = generated_data.get("marking_scheme", {})
    ideal_answer = generated_data.get("ideal_answer", "")

    for sample in generated_data["sample_evaluations"]:
        # Each line is a complete (input → output) training example
        input_text = (
            f"You are a CBSE Grade {grade} {subject} examiner.\n"
            f"Question: {question_text}\n"
            f"Marking Scheme: {json.dumps(marking_scheme)}\n"
            f"Ideal Answer: {ideal_answer}\n"
            f"Student Answer: {sample['student_answer']}\n\n"
            f"Evaluate this answer strictly per CBSE marking guidelines."
        )

        output_text = json.dumps({
            "marks_obtained": sample["expected_marks"],
            "total_marks": marking_scheme.get("total_marks", 3),
            "quality": sample["quality"],
            "feedback": sample.get("expected_feedback", ""),
        })

        lines.append(json.dumps({
            "messages": [
                {"role": "system", "content": f"You are a strict CBSE Grade {grade} {subject} examiner."},
                {"role": "user", "content": input_text},
                {"role": "assistant", "content": output_text},
            ]
        }))

    return lines


def process_subject(grade, subject, parsed_data, output_dir):
    """Process all questions from a parsed subject and generate training data."""
    output_file = os.path.join(output_dir, f"grade_{grade}_{subject.replace(' ', '_')}.jsonl")
    os.makedirs(output_dir, exist_ok=True)

    all_questions = []
    for chapter in parsed_data:
        chapter_context = chapter.get("raw_text_preview", "")
        for q in chapter.get("questions", []):
            all_questions.append({
                "text": q["question_text"],
                "context": chapter_context,
            })

    if not all_questions:
        print(f"    No questions found for Grade {grade} {subject}")
        return 0

    print(f"    Generating training data for {len(all_questions)} questions...")

    total_lines = 0
    with open(output_file, "w", encoding="utf-8") as f:
        for i, q in enumerate(all_questions):
            generated = generate_training_pair(grade, subject, q["text"], q["context"])
            if generated:
                lines = question_to_jsonl_lines(grade, subject, q["text"], generated)
                for line in lines:
                    f.write(line + "\n")
                    total_lines += 1

            # Rate limiting
            time.sleep(1)

            if (i + 1) % 10 == 0:
                print(f"      Progress: {i+1}/{len(all_questions)} questions processed")

    print(f"    ✅ Generated {total_lines} training examples → {output_file}")
    return total_lines


def main():
    parser = argparse.ArgumentParser(description="Generate Fine-tuning Training Data")
    parser.add_argument("--input", default=os.path.join(os.path.dirname(__file__), "ncert_parsed"),
                        help="Directory with parsed NCERT JSON files")
    parser.add_argument("--output", default=os.path.join(os.path.dirname(__file__), "training_data"),
                        help="Output directory for JSONL files")
    parser.add_argument("--grade", default=None, help="Specific grade to process")
    parser.add_argument("--subject", default=None, help="Specific subject to process")
    args = parser.parse_args()

    print("🧠 CBSE Training Data Generator")
    print(f"   Input: {args.input}")
    print(f"   Output: {args.output}")

    total = 0
    for grade_dir in sorted(os.listdir(args.input)):
        grade_path = os.path.join(args.input, grade_dir)
        if not os.path.isdir(grade_path):
            continue

        grade_num = grade_dir.replace("grade_", "")
        if args.grade and grade_num != args.grade:
            continue

        print(f"\n📚 Grade {grade_num}")

        for subject_file in sorted(os.listdir(grade_path)):
            if not subject_file.endswith(".json"):
                continue

            subject_name = subject_file.replace(".json", "").replace("_", " ")
            if args.subject and subject_name.lower() != args.subject.lower():
                continue

            print(f"   📘 {subject_name}")

            with open(os.path.join(grade_path, subject_file), "r", encoding="utf-8") as f:
                parsed_data = json.load(f)

            count = process_subject(grade_num, subject_name, parsed_data, args.output)
            total += count

    print(f"\n{'='*50}")
    print(f"  Total training examples generated: {total}")
    print(f"  Output directory: {args.output}")


if __name__ == "__main__":
    main()
