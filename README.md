# FastAPI Notes App

Simple notes API and single-page UI backed by SQLite.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

```bash
uvicorn main:app --reload
```

Open http://127.0.0.1:8000

## Tests

```bash
pytest
```

## Configuration

Set `DB_PATH` to change the SQLite file path (default: `notes.db`).
