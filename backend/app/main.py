import os
import re

import fitz
from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from google import genai
from pydantic import BaseModel, Field, ValidationError
from fastapi.middleware.cors import CORSMiddleware
import time

from google.genai import errors

load_dotenv()

app = FastAPI(
    title="AI Flashcard Generator API",
    version="1.0.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

api_key = os.getenv("GEMINI_API_KEY")
model_name = os.getenv("GEMINI_MODEL")

client = genai.Client(api_key=api_key) if api_key else None


class Flashcard(BaseModel):
    question: str = Field(min_length=1)
    answer: str = Field(min_length=1)


class FlashcardCollection(BaseModel):
    flashcards: list[Flashcard]


@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "gemini_configured": client is not None,
        "model": model_name,
    }


def extract_pdf_text(pdf_content: bytes) -> tuple[str, int]:
    try:
        document = fitz.open(
            stream=pdf_content,
            filetype="pdf",
        )
    except Exception as error:
        raise HTTPException(
            status_code=400,
            detail="Não foi possível abrir o PDF.",
        ) from error

    extracted_pages: list[str] = []

    try:
        for page_number, page in enumerate(document, start=1):
            page_text = page.get_text("text").strip()

            if page_text:
                extracted_pages.append(
                    f"[Página {page_number}]\n{page_text}"
                )

        return "\n\n".join(extracted_pages), len(document)

    finally:
        document.close()


def clean_text(text: str) -> str:
    text = text.replace("\x00", "")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def split_text(
    text: str,
    chunk_size: int = 5000,
    overlap: int = 300,
) -> list[str]:
    chunks: list[str] = []
    start = 0

    while start < len(text):
        end = min(start + chunk_size, len(text))
        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end >= len(text):
            break

        start = end - overlap

    return chunks


def generate_flashcards_from_chunk(
    text_chunk: str,
    quantity: int,
) -> list[Flashcard]:
    if client is None:
        raise HTTPException(
            status_code=500,
            detail="GEMINI_API_KEY não foi configurada.",
        )

    if not model_name:
        raise HTTPException(
            status_code=500,
            detail="GEMINI_MODEL não foi configurado.",
        )

    prompt = f"""
Crie exatamente {quantity} flashcards com base apenas no texto fornecido.

Regras:
- Escreva em português brasileiro.
- Não invente informações.
- Crie perguntas claras e específicas.
- Produza respostas completas, mas objetivas.
- Evite perguntas repetidas.
- Priorize conceitos, definições, causas, relações e processos.
- Não mencione que recebeu um texto.
- Não use Markdown.

Texto:

{text_chunk}
"""

    try:
        max_attempts = 4
        response = None

        for attempt in range(max_attempts):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config={
                        "response_mime_type": "application/json",
                        "response_json_schema": (
                            FlashcardCollection.model_json_schema()
                        ),
                    },
                )

                break

            except errors.ServerError:
                is_last_attempt = attempt == max_attempts - 1

                if is_last_attempt:
                    raise

                wait_seconds = 2**attempt
                time.sleep(wait_seconds)

        if response is None or not response.text:
            raise HTTPException(
                status_code=502,
                detail="O Gemini retornou uma resposta vazia.",
            )

        result = FlashcardCollection.model_validate_json(
            response.text
        )

        return result.flashcards

    except HTTPException:
        raise

    except ValidationError as error:
        raise HTTPException(
            status_code=502,
            detail="O Gemini retornou dados em formato inválido.",
        ) from error

    except Exception as error:
        raise HTTPException(
            status_code=502,
            detail=f"Erro ao acessar o Gemini: {error}",
        ) from error

def remove_duplicate_flashcards(
    flashcards: list[Flashcard],
) -> list[Flashcard]:
    unique_flashcards: list[Flashcard] = []
    existing_questions: set[str] = set()

    for flashcard in flashcards:
        normalized_question = re.sub(
            r"\s+",
            " ",
            flashcard.question.lower().strip(),
        )

        if normalized_question not in existing_questions:
            existing_questions.add(normalized_question)
            unique_flashcards.append(flashcard)

    return unique_flashcards


@app.post("/flashcards/generate")
async def generate_flashcards(
    file: UploadFile = File(...),
    quantity: int = Form(5),
):
    if file.content_type != "application/pdf":
        raise HTTPException(
            status_code=400,
            detail="O arquivo enviado deve ser um PDF.",
        )

    if quantity < 1 or quantity > 20:
        raise HTTPException(
            status_code=400,
            detail="A quantidade deve estar entre 1 e 20.",
        )

    content = await file.read()

    if not content:
        raise HTTPException(
            status_code=400,
            detail="O arquivo está vazio.",
        )

    max_size = 10 * 1024 * 1024

    if len(content) > max_size:
        raise HTTPException(
            status_code=400,
            detail="O PDF deve ter no máximo 10 MB.",
        )

    extracted_text, page_count = extract_pdf_text(content)

    if not extracted_text:
        raise HTTPException(
            status_code=400,
            detail=(
                "Não foi encontrado texto no PDF. "
                "O arquivo pode conter apenas imagens."
            ),
        )

    cleaned_text = clean_text(extracted_text)

    chunks = split_text(
        text=cleaned_text,
        chunk_size=5000,
        overlap=300,
    )

    selected_chunks = chunks[:5]

    generated_flashcards: list[Flashcard] = []

    for index, chunk in enumerate(selected_chunks):
        remaining = quantity - len(generated_flashcards)

        if remaining <= 0:
            break

        remaining_chunks = len(selected_chunks) - index

        current_quantity = max(
            1,
            (remaining + remaining_chunks - 1)
            // remaining_chunks,
        )

        chunk_flashcards = generate_flashcards_from_chunk(
            text_chunk=chunk,
            quantity=current_quantity,
        )

        generated_flashcards.extend(chunk_flashcards)

    unique_flashcards = remove_duplicate_flashcards(
        generated_flashcards
    )

    final_flashcards = unique_flashcards[:quantity]

    return {
        "filename": file.filename,
        "page_count": page_count,
        "chunk_count": len(chunks),
        "flashcard_count": len(final_flashcards),
        "flashcards": [
            flashcard.model_dump()
            for flashcard in final_flashcards
        ],
    }