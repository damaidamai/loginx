# Loginx

AI-driven automated weak password testing platform.

## Project Structure

- `backend/`: FastAPI application
- `frontend/`: Next.js application

## How to Run

### Prerequisites
- Node.js & pnpm
- Python & uv
- Gemini API Key (optional, for AI analysis)

### Environment Setup
Create a `.env` file in the `backend` directory:
```bash
cd backend
echo "GEMINI_API_KEY=your_api_key_here" > .env
```

To get a Gemini API key:
1. Visit https://aistudio.google.com/app/apikey
2. Create a new API key
3. Add it to the `.env` file

### 1. Start Backend
```bash
cd backend
uv run uvicorn app.main:app --reload
```
The API will be available at `http://localhost:8000`.
Docs: `http://localhost:8000/docs`

### 2. Start Frontend
```bash
cd frontend
pnpm dev
```
The UI will be available at `http://localhost:3000`.

## Testing Phase 2 (Probe)
1. Go to `http://localhost:3000/tasks/new`
2. Enter a URL (e.g., `https://github.com/login`)
3. Click "Probe"
4. Review the AI analysis (if API key is configured)
