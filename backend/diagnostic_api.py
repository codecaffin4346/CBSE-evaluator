import os
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

def diagnostic():
    api_key = os.getenv("GOOGLE_API_KEY")
    print(f"Checking API Key: {api_key[:5]}...{api_key[-5:]}")
    
    if not api_key:
        print("[ERROR] No API Key found in .env")
        return

    genai.configure(api_key=api_key)
    model = genai.GenerativeModel('gemini-1.5-flash')
    
    try:
        print("Attempting to generate 1 token...")
        response = model.generate_content("Hi", generation_config={"max_output_tokens": 1})
        print(f"[SUCCESS] API is online. Response: {response.text}")
    except Exception as e:
        print(f"[FAILURE] API Error: {e}")
        if "429" in str(e) or "Quota" in str(e):
            print("--- QUOTA EXCEEDED ---")
            print("Your Gemini API key has hit the daily limit (20-60 requests/day for free tier).")
        elif "401" in str(e) or "invalid" in str(e).lower():
            print("--- INVALID API KEY ---")
        else:
            print(f"--- UNKNOWN ERROR: {e} ---")

if __name__ == "__main__":
    diagnostic()
