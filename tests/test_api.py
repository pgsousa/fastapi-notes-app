from fastapi.testclient import TestClient

from main import create_app


def test_create_and_list_notes(tmp_path):
    db_path = tmp_path / "test.db"
    app = create_app(str(db_path))
    client = TestClient(app)

    response = client.post("/api/notes", json={"text": "hello"})
    assert response.status_code == 201
    data = response.json()
    assert data["id"] == 1
    assert data["text"] == "hello"
    assert "created_at" in data

    response = client.get("/api/notes")
    assert response.status_code == 200
    notes = response.json()
    assert len(notes) == 1
    assert notes[0]["text"] == "hello"


def test_delete_note(tmp_path):
    db_path = tmp_path / "test.db"
    app = create_app(str(db_path))
    client = TestClient(app)

    create = client.post("/api/notes", json={"text": "to delete"})
    note_id = create.json()["id"]

    response = client.delete(f"/api/notes/{note_id}")
    assert response.status_code == 204

    response = client.get("/api/notes")
    assert response.status_code == 200
    assert response.json() == []
