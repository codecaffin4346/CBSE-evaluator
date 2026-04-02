import os
from evaluator import Evaluator
import json

def test_evaluation():
    os.environ["GOOGLE_API_KEY"] = os.getenv("GOOGLE_API_KEY", "YOUR_KEY_HERE")
    
    evaluator = Evaluator('subjects.json')
    
    # Test Question (Magnesium Ribbon)
    grade = "10"
    subject = "Science"
    q_id = "sci_10_ch1_q1"
    
    # Partial student answer
    student_answer = "The magnesium ribbon should be cleaned because it has a layer on it from the air. Cleaning it makes it burn better."
    
    print(f"--- Testing Evaluation ---")
    print(f"Question ID: {q_id}")
    print(f"Student Answer: {student_answer}\n")
    
    result = evaluator.evaluate(grade, subject, q_id, student_answer)
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    test_evaluation()
