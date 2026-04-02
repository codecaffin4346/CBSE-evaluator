import requests
import json

url = "http://localhost:5000/evaluate"
payload = {
    "grade": "10",
    "subject": "Science",
    "q_id": "custom",
    "custom_question": "What is the role of HCl in stomach?",
    "answer": "It helps in digestion and kills bacteria."
}

try:
    response = requests.post(url, json=payload)
    print(f"Status: {response.status_code}")
    print(f"Content: {json.dumps(response.json(), indent=2)}")
except Exception as e:
    print(f"Test failed: {e}")
