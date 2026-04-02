from flask import Flask, request, jsonify
from flask_cors import CORS
from evaluator import Evaluator
import os

app = Flask(__name__)
CORS(app)

evaluator = Evaluator('subjects.json')

@app.route('/health', methods=['GET'])
def health():
    return jsonify({"status": "ok"})

@app.route('/questions/<grade>/<subject>', methods=['GET'])
def get_questions(grade, subject):
    questions = evaluator.get_question(grade, subject)
    # Return full data so frontend has access to ideal_answer and keywords
    return jsonify(questions)

@app.route('/evaluate', methods=['POST'])
def evaluate():
    data = request.json
    grade = data.get('grade')
    subject = data.get('subject')
    q_id = data.get('q_id')
    answer = data.get('answer')
    custom_question = data.get('custom_question')  # New field
    
    if not all([grade, subject, q_id, answer]):
        return jsonify({"error": "Missing required fields"}), 400
        
    result = evaluator.evaluate(grade, subject, q_id, answer, custom_question=custom_question)
    return jsonify(result)

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port, debug=True)
