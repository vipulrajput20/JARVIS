import sqlite3
from pathlib import Path


# =====================================
# DATABASE CONFIGURATION
# =====================================

BASE_DIR = Path(__file__).resolve().parent.parent

DATABASE_DIR = BASE_DIR / "database"

DATABASE_PATH = DATABASE_DIR / "jarvis.db"


# =====================================
# DATABASE CONNECTION
# =====================================

def get_connection():

    DATABASE_DIR.mkdir(exist_ok=True)

    connection = sqlite3.connect(DATABASE_PATH)

    return connection


# =====================================
# INITIALIZE DATABASE
# =====================================

def initialize_memory():

    connection = get_connection()

    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chat_history (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            role TEXT NOT NULL,

            message TEXT NOT NULL,

            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

        )
    """)

    connection.commit()

    connection.close()

    print("[JARVIS MEMORY] Database initialized successfully.")


# =====================================
# SAVE MESSAGE
# =====================================

def save_message(role, message):

    if role not in ["user", "assistant"]:
        raise ValueError("Invalid message role.")

    if not message or not message.strip():
        return

    connection = get_connection()

    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO chat_history (role, message)

        VALUES (?, ?)
    """, (role, message))

    connection.commit()

    connection.close()


# =====================================
# LOAD RECENT CONVERSATIONS
# =====================================

def load_memory(limit=20):

    connection = get_connection()

    cursor = connection.cursor()

    cursor.execute("""
        SELECT role, message

        FROM chat_history

        ORDER BY id DESC

        LIMIT ?
    """, (limit,))

    records = cursor.fetchall()

    connection.close()

    records.reverse()

    conversation_history = []

    for role, message in records:

        conversation_history.append({

            "role": role,

            "content": message

        })

    return conversation_history


# =====================================
# CLEAR CHAT HISTORY
# =====================================

def clear_memory():

    connection = get_connection()

    cursor = connection.cursor()

    cursor.execute("DELETE FROM chat_history")

    connection.commit()

    connection.close()

    print("[JARVIS MEMORY] Chat history cleared.")