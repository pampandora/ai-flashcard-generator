# AI Flashcard Generator

Aplicação web que utiliza Inteligência Artificial para transformar o conteúdo de arquivos PDF em flashcards de estudo automaticamente.

O usuário envia um PDF, o backend extrai e processa o texto, envia trechos para o Gemini e retorna perguntas e respostas que podem ser revisadas e exportadas.

## Funcionalidades

- Upload de arquivos PDF
- Extração automática do texto
- Divisão do conteúdo em blocos
- Geração de flashcards com IA
- Definição da quantidade de flashcards
- Edição de perguntas e respostas
- Exclusão de flashcards
- Exportação em JSON
- Exportação em CSV
- Exportação em formato compatível com Anki
- Tratamento automático de falhas temporárias da API
- Validação de arquivos e respostas da IA

## Tecnologias utilizadas

### Frontend

- React
- TypeScript
- Vite
- Axios
- CSS

### Backend

- Python
- FastAPI
- Uvicorn
- Pydantic
- PyMuPDF
- python-dotenv

### Inteligência Artificial

- Google Gemini API
- SDK `google-genai`

## Arquitetura

PDF
 ↓
Frontend React
 ↓
FastAPI
 ↓
Extração do texto com PyMuPDF
 ↓
Limpeza e divisão do texto
 ↓
Gemini API
 ↓
Validação com Pydantic
 ↓
Flashcards
 ↓
JSON / CSV / Anki
