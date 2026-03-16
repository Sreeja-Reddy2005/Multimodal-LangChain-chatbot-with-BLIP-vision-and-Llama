import sqlite3


def create_tables():

    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS conversations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        title TEXT
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        conversation_id INTEGER,
        role TEXT,
        content TEXT
    )
    """)

    conn.commit()
    conn.close()


def create_conversation(user_id, title):

    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()

    cursor.execute("""
    INSERT INTO conversations (user_id,title)
    VALUES (?,?)
    """,(user_id,title))

    convo_id = cursor.lastrowid

    conn.commit()
    conn.close()

    return convo_id


def save_message(conversation_id, role, content):

    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()

    cursor.execute("""
    INSERT INTO messages (conversation_id,role,content)
    VALUES (?,?,?)
    """,(conversation_id,role,content))

    conn.commit()
    conn.close()


def get_conversations(user_id):

    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()

    cursor.execute("""
    SELECT id,title
    FROM conversations
    WHERE user_id=?
    ORDER BY id DESC
    """,(user_id,))

    rows = cursor.fetchall()

    conn.close()

    return rows


def get_messages(conversation_id):

    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()

    cursor.execute("""
    SELECT role,content
    FROM messages
    WHERE conversation_id=?
    """,(conversation_id,))

    rows = cursor.fetchall()

    conn.close()

    history = []

    for r in rows:

        history.append({
            "role": r[0],
            "content": r[1]
        })

    return history


def delete_conversation(conversation_id):

    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM messages WHERE conversation_id=?",
        (conversation_id,)
    )

    cursor.execute(
        "DELETE FROM conversations WHERE id=?",
        (conversation_id,)
    )

    conn.commit()
    conn.close()