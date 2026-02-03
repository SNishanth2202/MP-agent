import google.generativeai as genai
import os
from dotenv import load_dotenv

load_dotenv(os.path.join(os.getcwd(), "src", ".env"))
api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    with open("my_models.txt", "w", encoding="utf-8") as f:
        f.write("Error: KEY NOT FOUND")
else:
    genai.configure(api_key=api_key)
    with open("my_models.txt", "w", encoding="utf-8") as f:
        try:
            for m in genai.list_models():
                if 'generateContent' in m.supported_generation_methods:
                    f.write(f"{m.name}\n")
        except Exception as e:
            f.write(f"Error: {e}")
