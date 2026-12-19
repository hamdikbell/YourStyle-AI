import os, json
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

r = client.models.generate_content(
    model=os.environ["GEMINI_MODEL"],
    contents="Return a JSON object with the key 'styles' listing 3 fashion styles.",
    config=types.GenerateContentConfig(response_mime_type="application/json"),
)
print(r.text)
print(json.loads(r.text))