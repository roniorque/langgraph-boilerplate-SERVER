import os
from dotenv import load_dotenv

load_dotenv()

print("Environment Variable Check")
print("=" * 30)
print(f"LLM_API_URL: {os.getenv('LLM_API_URL', 'NOT_SET')}")
print(f"LLM_MODEL: {os.getenv('LLM_MODEL', 'NOT_SET')}")
print(f"MODEL_ACCESS_KEY: {os.getenv('MODEL_ACCESS_KEY', 'NOT_SET')[:10]}..." if os.getenv('MODEL_ACCESS_KEY') else 'NOT_SET')

# Test what the main.py variables would be
API_URL = os.getenv("LLM_API_URL", "https://api.openai.com/v1/responses")
MODEL = os.getenv("LLM_MODEL", "gpt-5")
API_KEY = os.getenv("MODEL_ACCESS_KEY", "dummy-key")

print(f"\nMain.py variables:")
print(f"API_URL: {API_URL}")
print(f"MODEL: {MODEL}")
print(f"API_KEY: {API_KEY[:10]}..." if API_KEY != "dummy-key" else "dummy-key")
