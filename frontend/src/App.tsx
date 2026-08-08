import { useState } from "react";
import type { ChangeEvent, FormEvent } from "react";
import axios from "axios";

interface Flashcard {
  question: string;
  answer: string;
}

interface GenerateResponse {
  filename: string;
  page_count: number;
  chunk_count: number;
  flashcard_count: number;
  flashcards: Flashcard[];
}

function App() {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [quantity, setQuantity] = useState(5);
  const [flashcards, setFlashcards] = useState<Flashcard[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState("");

  function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0] ?? null;

    setError("");
    setFlashcards([]);

    if (!file) {
      setSelectedFile(null);
      return;
    }

    if (file.type !== "application/pdf") {
      setSelectedFile(null);
      setError("Selecione um arquivo PDF.");
      return;
    }

    setSelectedFile(file);
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
  event.preventDefault();

  if (!selectedFile) {
    setError("Selecione um PDF antes de gerar os flashcards.");
    return;
  }

  setIsLoading(true);
  setError("");
  setFlashcards([]);

  const formData = new FormData();

  formData.append("file", selectedFile);
  formData.append("quantity", String(quantity));

  try {
    const response = await axios.post<GenerateResponse>(
      "http://127.0.0.1:8000/flashcards/generate",
      formData,
    );

    setFlashcards(response.data.flashcards);
  } catch (requestError) {
    console.error("Erro completo:", requestError);

    if (axios.isAxiosError(requestError)) {
      const detail = requestError.response?.data?.detail;

      if (!requestError.response) {
        setError(
          "Não foi possível conectar ao backend. Verifique se o FastAPI está rodando na porta 8000.",
        );
      } else if (typeof detail === "string") {
        setError(detail);
      } else {
        setError(
          `Erro ${requestError.response.status}: não foi possível gerar os flashcards.`,
        );
      }
    } else {
      setError("Ocorreu um erro inesperado.");
    }
  } finally {
    setIsLoading(false);
  }
}

  function updateFlashcard(
    index: number,
    field: keyof Flashcard,
    value: string,
  ) {
    setFlashcards((currentFlashcards) =>
      currentFlashcards.map((flashcard, currentIndex) =>
        currentIndex === index
          ? { ...flashcard, [field]: value }
          : flashcard,
      ),
    );
  }

  function removeFlashcard(index: number) {
  setFlashcards((currentFlashcards) =>
    currentFlashcards.filter((_, currentIndex) => currentIndex !== index),
  );
}

function downloadFile(
  content: string,
  filename: string,
  mimeType: string,
) {
  const blob = new Blob([content], { type: mimeType });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");

  link.href = url;
  link.download = filename;
  link.click();

  URL.revokeObjectURL(url);
}

function exportJson() {
  const content = JSON.stringify(flashcards, null, 2);

  downloadFile(
    content,
    "flashcards.json",
    "application/json;charset=utf-8",
  );
}

function escapeCsvField(value: string) {
  const escapedValue = value.replace(/"/g, '""');

  return `"${escapedValue}"`;
}

function exportCsv() {
  const header = "question,answer";

  const rows = flashcards.map((flashcard) =>
    [
      escapeCsvField(flashcard.question),
      escapeCsvField(flashcard.answer),
    ].join(","),
  );

  const content = "\uFEFF" + [header, ...rows].join("\n");

  downloadFile(
    content,
    "flashcards.csv",
    "text/csv;charset=utf-8",
  );
}

function sanitizeAnkiField(value: string) {
  return value
    .replace(/\t/g, " ")
    .replace(/\r?\n/g, "<br>")
    .trim();
}

function exportAnki() {
  const content = flashcards
    .map(
      (flashcard) =>
        `${sanitizeAnkiField(flashcard.question)}\t${sanitizeAnkiField(
          flashcard.answer,
        )}`,
    )
    .join("\n");

  downloadFile(
    content,
    "flashcards_anki.txt",
    "text/plain;charset=utf-8",
  );
}

  return (
    <main className="page">
      <section className="container">
        <header className="header">
          <span className="badge">IA para estudos</span>
          <h1>AI Flashcard Generator</h1>
          <p>
            Envie um PDF e transforme automaticamente o conteúdo em perguntas
            e respostas.
          </p>
        </header>

        <form className="upload-card" onSubmit={handleSubmit}>
          <label className="file-area">
            <span className="file-title">Selecionar arquivo PDF</span>
            <span className="file-description">
              Arquivos com até 10 MB e texto selecionável.
            </span>

            <input
              type="file"
              accept="application/pdf,.pdf"
              onChange={handleFileChange}
            />
          </label>

          {selectedFile && (
            <p className="selected-file">
              Arquivo selecionado: <strong>{selectedFile.name}</strong>
            </p>
          )}

          <label className="quantity-field">
            Quantidade de flashcards
            <input
              type="number"
              min={1}
              max={20}
              value={quantity}
              onChange={(event) => setQuantity(Number(event.target.value))}
            />
          </label>

          <button type="submit" disabled={isLoading}>
            {isLoading ? "Gerando flashcards..." : "Gerar flashcards"}
          </button>

          {error && <p className="error-message">{error}</p>}
        </form>

        {flashcards.length > 0 && (
          <section className="results">
            <div className="results-header">
              <h2>Flashcards gerados</h2>
              <span>{flashcards.length} cartões</span>
            </div>
            <div className="export-buttons">
            <button type="button" onClick={exportJson}>
              Exportar JSON
            </button>

            <button type="button" onClick={exportCsv}>
              Exportar CSV
            </button>

            <button type="button" onClick={exportAnki}>
              Exportar Anki
            </button>
          </div>

            <div className="flashcard-list">
              {flashcards.map((flashcard, index) => (
                <article className="flashcard" key={index}>
                  <div className="flashcard-header">
                    <strong>Flashcard {index + 1}</strong>

                    <button
                      className="delete-button"
                      type="button"
                      onClick={() => removeFlashcard(index)}
                    >
                      Excluir
                    </button>
                  </div>

                  <label>
                    Pergunta
                    <textarea
                      value={flashcard.question}
                      onChange={(event) =>
                        updateFlashcard(index, "question", event.target.value)
                      }
                    />
                  </label>

                  <label>
                    Resposta
                    <textarea
                      value={flashcard.answer}
                      onChange={(event) =>
                        updateFlashcard(index, "answer", event.target.value)
                      }
                    />
                  </label>
                </article>
              ))}
            </div>
          </section>
        )}
      </section>
    </main>
  );
}

export default App;