from core.memory import get_connection


# =====================================
# SMART MEMORY INITIALIZATION
# =====================================

def initialize_smart_memory():

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_memories (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                category TEXT NOT NULL,

                memory_key TEXT NOT NULL UNIQUE,

                memory_value TEXT NOT NULL,

                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

            )
        """)

        connection.commit()

        print("[SMART MEMORY] Initialized successfully.")

    finally:

        connection.close()


# =====================================
# SAVE MEMORY
# =====================================

def save_smart_memory(category, key, value):

    if not category or not key or not value:
        return False

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO user_memories
            (category, memory_key, memory_value)

            VALUES (?, ?, ?)

            ON CONFLICT(memory_key)

            DO UPDATE SET

                category = excluded.category,

                memory_value = excluded.memory_value,

                updated_at = CURRENT_TIMESTAMP

        """, (category, key, value))

        connection.commit()

        print("[SMART MEMORY] Information saved.")

        return True

    finally:

        connection.close()


# =====================================
# LOAD ALL MEMORIES
# =====================================

def get_all_memories():

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute("""
            SELECT category, memory_key, memory_value

            FROM user_memories

            ORDER BY id DESC
        """)

        records = cursor.fetchall()

        memories = []

        for category, key, value in records:

            memories.append({

                "category": category,

                "key": key,

                "value": value

            })

        return memories

    finally:

        connection.close()


# =====================================
# SEARCH MEMORY
# =====================================

def search_memory(query):

    if not query or not query.strip():
        return []

    connection = get_connection()

    try:

        cursor = connection.cursor()

        search_query = f"%{query.strip()}%"

        cursor.execute("""
            SELECT category, memory_key, memory_value

            FROM user_memories

            WHERE memory_key LIKE ?

            OR memory_value LIKE ?

            OR category LIKE ?

        """, (search_query, search_query, search_query))

        records = cursor.fetchall()

        return [

            {
                "category": row[0],

                "key": row[1],

                "value": row[2]

            }

            for row in records

        ]

    finally:

        connection.close()


# =====================================
# DELETE MEMORY
# =====================================

def delete_memory(key):

    if not key:
        return False

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute("""
            DELETE FROM user_memories

            WHERE memory_key = ?
        """, (key,))

        connection.commit()

        return cursor.rowcount > 0

    finally:

        connection.close()