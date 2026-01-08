from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from typing import Iterator

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel


def init_db(db_path: str) -> None:
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                text TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.commit()


@contextmanager
def get_db(db_path: str) -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


class NoteCreate(BaseModel):
    text: str


class NoteOut(BaseModel):
    id: int
    text: str
    created_at: str


HTML_PAGE = """<!doctype html>
<html lang=\"en\">
  <head>
    <meta charset=\"utf-8\" />
    <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\" />
    <title>Notes</title>
    <style>
      :root {
        color-scheme: light;
      }
      body {
        font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono",
          "Courier New", monospace;
        margin: 32px;
        background: #f6f6f6;
        color: #222;
      }
      .card {
        background: #fff;
        border: 1px solid #ddd;
        border-radius: 8px;
        padding: 16px;
        max-width: 640px;
      }
      form {
        display: flex;
        gap: 8px;
        margin-bottom: 16px;
      }
      input[type=\"text\"] {
        flex: 1;
        padding: 8px;
      }
      button {
        padding: 8px 12px;
        cursor: pointer;
      }
      ul {
        list-style: none;
        padding: 0;
        margin: 0;
      }
      li {
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 8px 0;
        border-bottom: 1px dashed #ddd;
      }
      small {
        color: #666;
      }
    </style>
  </head>
  <body>
    <div class=\"card\">
      <h1>Notes</h1>
      <form id=\"note-form\">
        <input id=\"note-text\" type=\"text\" placeholder=\"New note\" required />
        <button type=\"submit\">Add</button>
      </form>
      <ul id=\"notes\"></ul>
    </div>

    <script>
      const list = document.getElementById("notes");
      const form = document.getElementById("note-form");
      const input = document.getElementById("note-text");

      async function fetchNotes() {
        const res = await fetch("/api/notes");
        const notes = await res.json();
        list.innerHTML = "";
        for (const note of notes) {
          const item = document.createElement("li");
          item.innerHTML = `
            <span>${note.text} <small>(${note.created_at})</small></span>
            <button data-id="${note.id}">Delete</button>
          `;
          item.querySelector("button").addEventListener("click", async () => {
            await fetch(`/api/notes/${note.id}`, { method: "DELETE" });
            fetchNotes();
          });
          list.appendChild(item);
        }
      }

      form.addEventListener("submit", async (event) => {
        event.preventDefault();
        const text = input.value.trim();
        if (!text) return;
        await fetch("/api/notes", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ text }),
        });
        input.value = "";
        fetchNotes();
      });

      fetchNotes();
    </script>
  </body>
</html>
"""


def create_app(db_path: str | None = None) -> FastAPI:
    app = FastAPI()
    db_path = db_path or os.environ.get("DB_PATH", "notes.db")
    init_db(db_path)

    @app.get("/", response_class=HTMLResponse)
    def index() -> str:
        return HTML_PAGE

    @app.get("/api/notes", response_model=list[NoteOut])
    def list_notes() -> list[NoteOut]:
        with get_db(db_path) as conn:
            rows = conn.execute(
                "SELECT id, text, created_at FROM notes ORDER BY id DESC"
            ).fetchall()
            return [NoteOut(**dict(row)) for row in rows]

    @app.post("/api/notes", response_model=NoteOut, status_code=201)
    def create_note(note: NoteCreate) -> NoteOut:
        text = note.text.strip()
        if not text:
            raise HTTPException(status_code=400, detail="Text is required")
        created_at = datetime.utcnow().isoformat(timespec="seconds") + "Z"
        with get_db(db_path) as conn:
            cursor = conn.execute(
                "INSERT INTO notes (text, created_at) VALUES (?, ?)",
                (text, created_at),
            )
            conn.commit()
            note_id = cursor.lastrowid
            return NoteOut(id=note_id, text=text, created_at=created_at)

    @app.delete("/api/notes/{note_id}", status_code=204)
    def delete_note(note_id: int) -> None:
        with get_db(db_path) as conn:
            cursor = conn.execute("DELETE FROM notes WHERE id = ?", (note_id,))
            conn.commit()
            if cursor.rowcount == 0:
                raise HTTPException(status_code=404, detail="Note not found")
        return None

    return app


app = create_app()
