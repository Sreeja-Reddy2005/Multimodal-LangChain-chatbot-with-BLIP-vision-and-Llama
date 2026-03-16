import sqlite3

def register(username, password):

    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()

    cursor.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, username TEXT, password TEXT)")

    try:
        cursor.execute("INSERT INTO users (username,password) VALUES (?,?)",(username,password))
        conn.commit()
        return True
    except:
        return False


def login(username,password):

    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM users WHERE username=? AND password=?",(username,password))

    user = cursor.fetchone()

    if user:
        return type("User",(object,),{"id":user[0]})

    return None