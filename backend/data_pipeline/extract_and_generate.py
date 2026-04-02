"""
NCERT Question Extractor + Training Data Generator (Combined)
=============================================================
Reads downloaded NCERT PDFs, uses Gemini to extract questions AND
generate training pairs in one pass. Much more accurate than regex.

Usage:
    python extract_and_generate.py --grade 10 --subject Science
    python extract_and_generate.py  (processes all downloaded data)
"""

import os
import re
import json
import time
import argparse
import fitz  # PyMuPDF
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))

try:
    import google.generativeai as genai
    api_key = os.getenv("GOOGLE_API_KEY")
    if api_key:
        genai.configure(api_key=api_key)
        MODEL = genai.GenerativeModel("models/gemini-flash-latest")
        print(f"[OK] Gemini API configured")
    else:
        MODEL = None
        print("[!] No GOOGLE_API_KEY found. Create a .env file with GOOGLE_API_KEY=your_key")
except ImportError:
    MODEL = None
    print("[!] google-generativeai not installed. Run: pip install google-generativeai")


EXTRACTION_PROMPT = """You are an NCERT textbook expert. I am giving you text extracted from a chapter of an NCERT textbook.

**Your job**: Extract ALL exercise/in-text questions from this chapter text. For each question, also generate:
1. The ideal CBSE answer (full marks worthy)
2. A marking scheme with step-by-step criteria
3. Essential keywords needed for marks
4. The appropriate marks allocation (1, 2, 3, or 5 marks based on question type)

Chapter details:
- Grade: {grade}
- Subject: {subject}
- Chapter: {chapter_name}

**CHAPTER TEXT**:
{chapter_text}

**RESPOND WITH VALID JSON ONLY**, in this exact format:
{{
  "chapter_name": "{chapter_name}",
  "questions": [
    {{
      "question_number": 1,
      "question_text": "Full question text",
      "question_type": "short_answer|long_answer|very_short|numerical",
      "marks": 2,
      "ideal_answer": "Complete model answer that would get full marks",
      "marking_scheme": [
        {{"step": "Step/criteria description", "marks": 1}},
        {{"step": "Another criteria", "marks": 1}}
      ],
      "keywords": ["keyword1", "keyword2"]
    }}
  ]
}}

IMPORTANT:
- Extract EVERY question you can find (exercise questions, in-text questions, etc.)
- Write ideal answers in CBSE board exam style
- Marking scheme should reflect actual CBSE evaluation practices
- If you can't find any questions, return {{"chapter_name": "{chapter_name}", "questions": []}}
"""

TRAINING_PAIR_PROMPT = """You are a CBSE Grade {grade} {subject} examiner.

For the following question and ideal answer, generate 3 sample student answers at different quality levels.

Question: {question}
Marks: {marks}
Ideal Answer: {ideal_answer}
Keywords required: {keywords}

Generate EXACTLY 3 student answer samples:
1. **perfect** (90-100% marks): Near-perfect answer with all key points
2. **partial** (40-70% marks): Decent but missing some key points or has minor errors
3. **weak** (0-30% marks): Poor answer with major gaps, wrong concepts, or very incomplete

Respond with VALID JSON ONLY:
{{
  "samples": [
    {{
      "quality": "perfect",
      "student_answer": "...",
      "marks_awarded": {marks_90},
      "feedback": "Detailed examiner feedback"
    }},
    {{
      "quality": "partial",
      "student_answer": "...",
      "marks_awarded": {marks_50},
      "feedback": "Detailed examiner feedback"
    }},
    {{
      "quality": "weak",
      "student_answer": "...",
      "marks_awarded": {marks_low},
      "feedback": "Detailed examiner feedback"
    }}
  ]
}}"""


def extract_chapter_text(pdf_path):
    """Extract full text from a chapter PDF."""
    try:
        doc = fitz.open(pdf_path)
        full_text = ""
        for page in doc:
            full_text += page.get_text("text") + "\n"
        doc.close()
        return full_text
    except Exception as e:
        print(f"    [!] Error reading {pdf_path}: {e}")
        return ""


def safe_generate(model, prompt, max_retries=5):
    """Generate content with exponential backoff for rate limits."""
    for attempt in range(max_retries):
        try:
            response = model.generate_content(prompt)
            return response
        except Exception as e:
            if "429" in str(e) or "quota" in str(e).lower():
                wait_time = (2 ** attempt) * 10 
                print(f"    [!] Rate limit reached. Retrying in {wait_time}s...")
                time.sleep(wait_time)
            else:
                raise e
    return None


BATCH_EXTRACTION_PROMPT = """You are a CBSE Grade {grade} {subject} expert and examiner.

I am giving you text extracted from an NCERT textbook chapter.
**YOUR TASK**:
1. Extract ALL questions (exercise, in-text, etc.) from the text.
2. For EACH question, generate:
   - The Ideal CBSE Answer.
   - A step-wise marking scheme.
   - Key terms required for full marks.
   - EXACTLY 3 student answer samples at different quality levels:
     - **perfect**: 90-100% marks, includes all keywords.
     - **partial**: 40-70% marks, missing some points or minor errors.
     - **weak**: 0-30% marks, major conceptual gaps.
   - Examiner feedback for each student sample.

Chapter: {chapter_name}
Target Marks distribution: 1, 2, 3, or 5 marks per question based on complexity.

**CHAPTER TEXT**:
{chapter_text}

**RESPOND WITH VALID JSON ONLY** in this format:
{{
  "chapter_name": "{chapter_name}",
  "results": [
    {{
      "question_text": "...",
      "marks": 3,
      "ideal_answer": "...",
      "marking_scheme": [{{"step": "...", "marks": 1}}],
      "keywords": ["...", "..."],
      "samples": [
        {{
          "quality": "perfect",
          "student_answer": "...",
          "marks_awarded": 3,
          "feedback": "..."
        }},
        {{
          "quality": "partial",
          "student_answer": "...",
          "marks_awarded": 2,
          "feedback": "..."
        }},
        {{
          "quality": "weak",
          "student_answer": "...",
          "marks_awarded": 0,
          "feedback": "..."
        }}
      ]
    }}
  ]
}}

IMPORTANT:
- Extract as many questions as possible but ensure high quality.
- If the chapter text is very long, focus on the Exercise questions at the end first.
- If no questions are found, return {{"chapter_name": "{chapter_name}", "results": []}}.
"""

def extract_and_generate_batch(grade, subject, chapter_name, chapter_text):
    """Process a whole chapter in one Gemini request."""
    if not MODEL:
        return None

    # Keep beginning and end of chapter text
    if len(chapter_text) > 40000:
        chapter_text = chapter_text[:10000] + "\n...[MIDDLE TRUNCATED]...\n" + chapter_text[-30000:]

    prompt = BATCH_EXTRACTION_PROMPT.format(
        grade=grade,
        subject=subject,
        chapter_name=chapter_name,
        chapter_text=chapter_text
    )

    try:
        response = safe_generate(MODEL, prompt)
        if not response: return None
        text = response.text.strip()
        text = re.sub(r'^```json\s*', '', text)
        text = re.sub(r'\s*```$', '', text)
        return json.loads(text)
    except Exception as e:
        print(f"    [!] Batch processing error: {e}")
        return None

def results_to_jsonl(grade, subject, results):
    """Convert batch results to JSONL training lines."""
    lines = []
    if not results or "results" not in results:
        return lines

    for res in results["results"]:
        q_text = res.get("question_text", "")
        total_marks = res.get("marks", 3)
        ideal_answer = res.get("ideal_answer", "")
        marking_scheme = res.get("marking_scheme", [])
        
        for sample in res.get("samples", []):
            input_text = (
                f"You are a CBSE Grade {grade} {subject} examiner.\n"
                f"Question ({total_marks} marks): {q_text}\n"
                f"Marking Scheme: {json.dumps(marking_scheme)}\n"
                f"Ideal Answer: {ideal_answer}\n\n"
                f"Student Answer: {sample['student_answer']}\n\n"
                f"Evaluate this answer strictly per CBSE marking guidelines. "
                f"Provide marks and detailed step-wise feedback."
            )

            output_text = json.dumps({
                "marks_obtained": sample["marks_awarded"],
                "total_marks": total_marks,
                "quality": sample["quality"],
                "feedback": sample.get("feedback", ""),
            })

            lines.append(json.dumps({
                "messages": [
                    {"role": "system", "content": f"You are a strict CBSE Grade {grade} {subject} examiner."},
                    {"role": "user", "content": input_text},
                    {"role": "assistant", "content": output_text},
                ]
            }))
    return lines

def process_grade_subject(grade, subject, pdfs_dir, output_dir):
    """Process all chapter PDFs using the batch approach."""
    os.makedirs(output_dir, exist_ok=True)
    pdf_files = sorted([f for f in os.listdir(pdfs_dir) if f.endswith(".pdf")])
    if not pdf_files: return
    
    questions_file = os.path.join(output_dir, f"grade_{grade}_{subject.replace(' ', '_')}_questions.json")
    training_file = os.path.join(output_dir, f"grade_{grade}_{subject.replace(' ', '_')}.jsonl")

    all_questions = []
    total_training_lines = 0

    # Load existing questions to skip
    if os.path.exists(questions_file):
        try:
            with open(questions_file, "r", encoding="utf-8") as f:
                all_questions = json.load(f)
        except: pass
    
    processed_chapters = set(q.get("chapter_name") for q in all_questions if "chapter_name" in q)

    with open(training_file, "a", encoding="utf-8") as tf:
        for pdf_file in pdf_files:
            chapter_name = os.path.splitext(pdf_file)[0]
            if chapter_name in processed_chapters:
                print(f"    Skipping completed chapter: {chapter_name}")
                continue

            print(f"\n    Processing Batch: {chapter_name}")
            pdf_path = os.path.join(pdfs_dir, pdf_file)
            chapter_text = extract_chapter_text(pdf_path)
            
            # Use Gemini for batch generation (1 request per chapter!)
            data = extract_and_generate_batch(grade, subject, chapter_name, chapter_text)
            
            if data and "results" in data:
                print(f"    Success! Found {len(data['results'])} questions")
                # Store metadata
                for q in data["results"]:
                    q["chapter_name"] = chapter_name
                    all_questions.append(q)
                
                # Write training lines
                lines = results_to_jsonl(grade, subject, data)
                for line in lines:
                    tf.write(line + "\n")
                    total_training_lines += 1
                tf.flush()
                
                # Save metadata incrementally
                with open(questions_file, "w", encoding="utf-8") as qf:
                    json.dump(all_questions, qf, indent=2, ensure_ascii=False)
            else:
                print(f"    Failed to extract from {chapter_name}")

            time.sleep(15) # Safety buffer

    print(f"\n  Batch Complete! Grade {grade} {subject}")
    return len(all_questions), total_training_lines

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--grade", default=None)
    parser.add_argument("--subject", default=None)
    parser.add_argument("--input", default="ncert_raw")
    parser.add_argument("--output", default="training_data")
    args = parser.parse_args()

    load_dotenv('../.env')
    genai.configure(api_key=os.environ.get("GOOGLE_API_KEY"))
    # Use Pro for batching if possible, else Flash
    global MODEL
    # Try gemini-1.5-pro or flash-latest
    try:
        # Check if pro is available as it's better for large batches
        MODEL = genai.GenerativeModel("models/gemini-pro-latest")
        print("[OK] Using models/gemini-pro-latest")
    except:
        MODEL = genai.GenerativeModel("models/gemini-flash-latest")
        print("[OK] Using models/gemini-flash-latest")

    total_q = 0
    total_t = 0

    # Ensure directories are absolute or relative to script
    input_dir = os.path.abspath(args.input)
    output_dir = os.path.abspath(args.output)

    if not os.path.exists(input_dir):
        print(f"Input dir {input_dir} not found")
        return

    for grade_dir in sorted(os.listdir(input_dir)):
        grade_path = os.path.join(input_dir, grade_dir)
        if not os.path.isdir(grade_path): continue
        grade_num = grade_dir.replace("grade_", "")
        if args.grade and grade_num != args.grade: continue

        for subject_dir in sorted(os.listdir(grade_path)):
            subject_path = os.path.join(grade_path, subject_dir)
            if not os.path.isdir(subject_path): continue
            subject_name = subject_dir.replace("_", " ")
            if args.subject and subject_name.lower() != args.subject.lower(): continue

            result = process_grade_subject(grade_num, subject_name, subject_path, output_dir)
            if result:
                total_q += result[0]
                total_t += result[1]

if __name__ == "__main__":
    main()

    print(f"\n{'='*60}")
    print(f"  ALL DONE!")
    print(f"  Total questions extracted: {total_q}")
    print(f"  Total training examples: {total_t}")
    print(f"  Output: {args.output}")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()
