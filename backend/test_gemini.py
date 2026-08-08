import os

from dotenv import load_dotenv
from google import genai


load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
model_name = os.getenv("GEMINI_MODEL", "gemini-3.5-flash")

if not api_key:
    raise RuntimeError(
        "GEMINI_API_KEY não foi encontrada no arquivo .env."
    )

client = genai.Client(api_key=api_key)

response = client.models.generate_content(
    model=model_name,
    contents=(
        "Explique o que é overfitting em uma frase, "
        "em português brasileiro."
    ),
)

print(response.text)