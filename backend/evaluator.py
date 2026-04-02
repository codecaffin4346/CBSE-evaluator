import json
import os
from dotenv import load_dotenv
import google.generativeai as genai

load_dotenv()

# Setup Gemini
# You'll need to specify an API key here, or ensure GOOGLE_API_KEY is in environment.
# Since I'm an agent, I should check if there's a way to use the available model directly.
# For now, I'll assume an environment variable but also provide a mock for local testing if needed.

from data_pipeline.rag_manager import RAGManager

class Evaluator:
    def __init__(self, subjects_file='subjects.json'):
        with open(subjects_file, 'r') as f:
            self.data = json.load(f)
        
        # Initialize RAG
        try:
            self.rag = RAGManager()
        except Exception as e:
            print(f"[ERROR] RAG initialization failed: {e}")
            self.rag = None
        
        # Configure genai
        api_key = os.getenv("GOOGLE_API_KEY")
        if api_key:
            genai.configure(api_key=api_key)
            # Use full model name verified from list_models()
            self.model = genai.GenerativeModel('models/gemini-2.0-flash')
        else:
            self.model = None

    def get_question(self, grade, subject, q_id=None):
        questions = self.data.get(str(grade), {}).get(subject, [])
        if not q_id:
            return questions
        for q in questions:
            if q['id'] == q_id:
                return q
        return None

    def evaluate(self, grade, subject, q_id, student_answer):
        question_data = self.get_question(grade, subject, q_id)
        if not question_data:
            return {"error": "Question not found"}

        marking_scheme = question_data['marking_scheme']
        total_marks = marking_scheme['total_marks']
        keywords = marking_scheme.get('keywords', [])
        
        # 1. RAG Context Retrieval
        ncert_context = ""
        if self.rag:
            ncert_context = self.rag.query(str(grade), subject, question_data['question'])
        
        # 2. Rule-based: Keyword match
        found_keywords = [k for k in keywords if k.lower() in student_answer.lower()]
        
        # 3. LLM-based: Detailed Reasoning with RAG Context
        if self.model:
            prompt = f"""
            You are a strict CBSE examiner for Grade {grade} {subject}.
            
            REFERENCE SYLLABUS CONTEXT (NCERT):
            {ncert_context}

            QUESTION: {question_data['question']}
            IDEAL ANSWER: {question_data['ideal_answer']}
            MARKING SCHEME STEPS: {json.dumps(marking_scheme['steps'])}
            STUDENT ANSWER: {student_answer}

            EVALUATION CRITERA:
            1. Use the NCERT context above as the ultimate ground truth for technical accuracy.
            2. Follow the marking scheme strictly. Award marks step-wise.
            3. Be encouraging but precise. If a technical term from the keywords or NCERT context is missing, deduct appropriately.

            RESPOND WITH VALID JSON ONLY:
            {{
                "marks_obtained": float,
                "total_marks": {total_marks},
                "step_breakdown": [{{ "criteria": str, "marks_awarded": float, "comment": str }}],
                "feedback": "Detailed feedback focusing on accuracy vs NCERT standards",
                "improvement_suggestions": "Specific steps to reach full marks next time"
            }}
            """
            try:
                response = self.model.generate_content(prompt)
                text = response.text.replace('```json', '').replace('```', '').strip()
                llm_eval = json.loads(text)
                return llm_eval
            except Exception as e:
                print(f"LLM Eval error: {e}")
                return self._mock_eval(marking_scheme, found_keywords, total_marks)
        else:
            return self._mock_eval(marking_scheme, found_keywords, total_marks)

    def _mock_eval(self, marking_scheme, found_keywords, total_marks):
        num_keywords = len(marking_scheme.get('keywords', []))
        found_count = len(found_keywords)
        score = (found_count / num_keywords) * total_marks if num_keywords > 0 else total_marks
        
        return {
            "marks_obtained": round(score, 1),
            "total_marks": total_marks,
            "step_breakdown": [
                {
                    "criteria": step['criteria'],
                    "marks_awarded": round((found_count / num_keywords) * step['marks'], 1) if num_keywords > 0 else step['marks'],
                    "comment": "Based on keyword matching (LLM Offline)."
                } for step in marking_scheme['steps']
            ],
            "feedback": "Automated evaluation based on keywords. LLM analysis unavailable.",
            "improvement_suggestions": "Try to include all key technical terms mentioned in NCERT."
        }
