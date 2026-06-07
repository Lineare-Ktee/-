# GymAI Coach Backend

GymAI Coach backend scaffold built with FastAPI.

## Default Database

The project now defaults to PostgreSQL for local development and deployment:

```env
DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/gymai
```

## Local PostgreSQL

Start PostgreSQL with Docker Compose:

```powershell
docker compose up -d postgres
```

Install dependencies:

```powershell
python -m pip install -e .
```

Run the API:

```powershell
uvicorn app.main:app --reload
```

## Docker

Build the application image:

```powershell
docker build -t gymai-coach .
```

Run the app container against the local PostgreSQL service:

```powershell
docker run --rm -p 8000:8000 `
  --env-file .env `
  gymai-coach
```

If you want to run the database and app together, keep using `docker compose up -d postgres` for PostgreSQL and run the app container separately so migrations and environment variables stay explicit.

## Real LLM

The backend can now call a real LLM for rhythm copy while keeping rule-based fallback enabled.

Set these environment variables to enable OpenAI:

```env
LLM_PROVIDER=openai
OPENAI_API_KEY=your_api_key
OPENAI_MODEL=gpt-4o-mini
OPENAI_TIMEOUT_SECONDS=20
OPENAI_MAX_RETRIES=1
```

Or enable DeepSeek:

```env
LLM_PROVIDER=deepseek
DEEPSEEK_API_KEY=your_api_key
DEEPSEEK_MODEL=deepseek-chat
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_TIMEOUT_SECONDS=20
DEEPSEEK_MAX_RETRIES=1
```

Behavior:

- Safety and workout planning stay rule-based
- Rhythm copy can use the LLM
- If the LLM call fails, the backend falls back to the built-in rule-based rhythm output

Open the API docs:

- `http://127.0.0.1:8000/docs`

## Tests

The automated tests override `DATABASE_URL` to a local SQLite file so they stay fast and isolated:

```powershell
pytest -q
```

## Alembic

Apply migrations:

```powershell
alembic upgrade head
```
