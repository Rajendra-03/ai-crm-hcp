from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import mysql.connector
import json
import os
from datetime import datetime
from agent import run_agent

app = FastAPI(title="HCP CRM AI Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── DB setup ──────────────────────────────────────────────────────────────────
def get_db():
    conn = mysql.connector.connect(
        host="localhost",
        user="root",
        password="root2003",
        database="hcp_crm",
        port=3306
    )
    return conn

def init_db():
    # First create database if not exists
    conn = mysql.connector.connect(
        host="localhost",
        user="root",
        password="root2003",
        port=3306
    )
    cursor = conn.cursor()
    cursor.execute("CREATE DATABASE IF NOT EXISTS hcp_crm")
    cursor.execute("USE hcp_crm")
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS interactions (
            id INT AUTO_INCREMENT PRIMARY KEY,
            hcp_name VARCHAR(255) NOT NULL,
            interaction_type VARCHAR(100),
            date VARCHAR(20),
            time VARCHAR(10),
            attendees TEXT,
            topics_discussed TEXT,
            materials_shared TEXT,
            samples_distributed TEXT,
            sentiment VARCHAR(20),
            outcomes TEXT,
            follow_up_actions TEXT,
            ai_suggested_followups TEXT,
            summary TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    cursor.close()
    conn.close()

init_db()

# ── Models ────────────────────────────────────────────────────────────────────
class InteractionCreate(BaseModel):
    hcp_name: str
    interaction_type: Optional[str] = "Meeting"
    date: Optional[str] = None
    time: Optional[str] = None
    attendees: Optional[str] = ""
    topics_discussed: Optional[str] = ""
    materials_shared: Optional[str] = ""
    samples_distributed: Optional[str] = ""
    sentiment: Optional[str] = "Neutral"
    outcomes: Optional[str] = ""
    follow_up_actions: Optional[str] = ""

class InteractionUpdate(BaseModel):
    hcp_name: Optional[str] = None
    interaction_type: Optional[str] = None
    date: Optional[str] = None
    time: Optional[str] = None
    attendees: Optional[str] = None
    topics_discussed: Optional[str] = None
    materials_shared: Optional[str] = None
    samples_distributed: Optional[str] = None
    sentiment: Optional[str] = None
    outcomes: Optional[str] = None
    follow_up_actions: Optional[str] = None

class ChatMessage(BaseModel):
    message: str
    interaction_id: Optional[int] = None

# ── Routes ────────────────────────────────────────────────────────────────────
@app.post("/interactions/")
def create_interaction(data: InteractionCreate):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO interactions
        (hcp_name, interaction_type, date, time, attendees, topics_discussed,
         materials_shared, samples_distributed, sentiment, outcomes, follow_up_actions)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """, (
        data.hcp_name, data.interaction_type, data.date, data.time,
        data.attendees, data.topics_discussed, data.materials_shared,
        data.samples_distributed, data.sentiment, data.outcomes, data.follow_up_actions
    ))
    conn.commit()
    interaction_id = cursor.lastrowid
    cursor.close()
    conn.close()
    return {"id": interaction_id, "message": "Interaction logged successfully"}

@app.get("/interactions/")
def list_interactions():
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM interactions ORDER BY created_at DESC")
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return rows

@app.get("/interactions/{interaction_id}")
def get_interaction(interaction_id: int):
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM interactions WHERE id=%s", (interaction_id,))
    row = cursor.fetchone()
    cursor.close()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Not found")
    return row

@app.put("/interactions/{interaction_id}")
def update_interaction(interaction_id: int, data: InteractionUpdate):
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM interactions WHERE id=%s", (interaction_id,))
    existing = cursor.fetchone()
    if not existing:
        cursor.close()
        conn.close()
        raise HTTPException(status_code=404, detail="Not found")

    updates = {k: v for k, v in data.dict().items() if v is not None}
    if not updates:
        cursor.close()
        conn.close()
        return {"message": "Nothing to update"}

    set_clause = ", ".join(f"{k}=%s" for k in updates)
    values = list(updates.values()) + [interaction_id]
    cursor.execute(f"UPDATE interactions SET {set_clause} WHERE id=%s", values)
    conn.commit()
    cursor.close()
    conn.close()
    return {"message": "Interaction updated successfully"}

@app.delete("/interactions/{interaction_id}")
def delete_interaction(interaction_id: int):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM interactions WHERE id=%s", (interaction_id,))
    conn.commit()
    cursor.close()
    conn.close()
    return {"message": "Deleted"}

@app.post("/agent/chat")
async def agent_chat(body: ChatMessage):
    result = await run_agent(body.message, body.interaction_id)
    return result

@app.get("/hcps/")
def list_hcps():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT hcp_name FROM interactions")
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return [r[0] for r in rows]