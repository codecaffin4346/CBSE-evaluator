import os
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

key = os.getenv("GOOGLE_API_KEY")
print(f"Key used: {key[:10]}...")

genai.configure(api_key=key)
# Try the most common 1.5 flash model with full path
model = genai.GenerativeModel('models/gemini-1.5-flash')

try:
    print("Testing models/gemini-1.5-flash...")
    response = model.generate_content("Say hello")
    print(f"Response: {response.text}")
except Exception as e:
    print(f"Error with models/gemini-1.5-flash: {e}")

try:
    print("\nTesting models/gemini-pro...")
    model_pro = genai.GenerativeModel('models/gemini-pro')
    response = model_pro.generate_content("Say hello")
    print(f"Response: {response.text}")
except Exception as e:
    print(f"Error with models/gemini-pro: {e}")
