import os
import sqlite3
from contextlib import asynccontextmanager
from typing import List, Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

DATA_DIR = os.getenv("DATA_DIR", "data")
DB_PATH = os.path.join(DATA_DIR, "todo.db")


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    os.makedirs(DATA_DIR, exist_ok=True)
    conn = get_conn()
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS items (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                title       TEXT    NOT NULL,
                description TEXT,
                completed   INTEGER NOT NULL DEFAULT 0
            )
            """
        )
        conn.commit()
    finally:
        conn.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="ToDo Service", version="1.0.0", lifespan=lifespan)


class ItemCreate(BaseModel):
    title: str
    description: Optional[str] = None
    completed: bool = False


class ItemUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    completed: Optional[bool] = None


class Item(BaseModel):
    id: int
    title: str
    description: Optional[str] = None
    completed: bool


def row_to_item(row: sqlite3.Row) -> Item:
    return Item(
        id=row["id"],
        title=row["title"],
        description=row["description"],
        completed=bool(row["completed"]),
    )


def fetch_item(conn: sqlite3.Connection, item_id: int) -> sqlite3.Row:
    row = conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Item not found")
    return row


@app.post("/items", response_model=Item, status_code=201)
def create_item(item: ItemCreate):
    conn = get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO items (title, description, completed) VALUES (?, ?, ?)",
            (item.title, item.description, int(item.completed)),
        )
        conn.commit()
        return row_to_item(fetch_item(conn, cur.lastrowid))
    finally:
        conn.close()


@app.get("/items", response_model=List[Item])
def list_items():
    conn = get_conn()
    try:
        rows = conn.execute("SELECT * FROM items ORDER BY id").fetchall()
        return [row_to_item(r) for r in rows]
    finally:
        conn.close()


@app.get("/items/{item_id}", response_model=Item)
def get_item(item_id: int):
    conn = get_conn()
    try:
        return row_to_item(fetch_item(conn, item_id))
    finally:
        conn.close()


@app.put("/items/{item_id}", response_model=Item)
def update_item(item_id: int, data: ItemUpdate):
    conn = get_conn()
    try:
        current = fetch_item(conn, item_id)
        title = data.title if data.title is not None else current["title"]
        description = (
            data.description if data.description is not None else current["description"]
        )
        completed = (
            int(data.completed) if data.completed is not None else current["completed"]
        )
        conn.execute(
            "UPDATE items SET title = ?, description = ?, completed = ? WHERE id = ?",
            (title, description, completed, item_id),
        )
        conn.commit()
        return row_to_item(fetch_item(conn, item_id))
    finally:
        conn.close()


@app.delete("/items/{item_id}")
def delete_item(item_id: int):
    conn = get_conn()
    try:
        fetch_item(conn, item_id)
        conn.execute("DELETE FROM items WHERE id = ?", (item_id,))
        conn.commit()
        return {"detail": f"Item {item_id} deleted"}
    finally:
        conn.close()
