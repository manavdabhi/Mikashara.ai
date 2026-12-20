import sqlite3
import bcrypt
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / 'users.db'

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    
    # Users table for authentication
    conn.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            cases_created INTEGER DEFAULT 0,
            documents_uploaded INTEGER DEFAULT 0,
            questions_asked INTEGER DEFAULT 0,
            total_queries INTEGER DEFAULT 0
        )
    ''')
    
    # Session history table
    conn.execute('''
        CREATE TABLE IF NOT EXISTS session_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            session_type TEXT NOT NULL,
            case_id INTEGER,
            question TEXT,
            answer TEXT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
        )
    ''')
    
    # Add missing columns if they don't exist
    for col in ['cases_created', 'documents_uploaded', 'questions_asked', 'total_queries']:
        try:
            conn.execute(f'ALTER TABLE users ADD COLUMN {col} INTEGER DEFAULT 0')
        except sqlite3.OperationalError:
            pass
    
    conn.commit()
    conn.close()

def create_user(username, password):
    init_db()
    conn = get_db_connection()
    try:
        password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        conn.execute('INSERT INTO users (username, password_hash) VALUES (?, ?)', 
                     (username, password_hash))
        conn.commit()
        return True, "User registered successfully."
    except sqlite3.IntegrityError:
        return False, "Username already exists."
    except Exception as e:
        return False, f"Database error: {e}"
    finally:
        conn.close()

def authenticate_user(username, password):
    init_db()
    conn = get_db_connection()
    user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
    conn.close()
    
    if user and bcrypt.checkpw(password.encode('utf-8'), user['password_hash'].encode('utf-8')):
        return True, user
    elif user:
        return False, "Incorrect password."
    else:
        return False, "Username not found."

def get_user_stats(username):
    init_db()
    conn = get_db_connection()
    user = conn.execute('SELECT cases_created, documents_uploaded, questions_asked, total_queries FROM users WHERE username = ?', 
                       (username,)).fetchone()
    conn.close()
    
    if user:
        return {
            "cases_created": user['cases_created'] or 0,
            "documents_uploaded": user['documents_uploaded'] or 0,
            "questions_asked": user['questions_asked'] or 0,
            "total_queries": user['total_queries'] or 0
        }
    return {
        "cases_created": 0,
        "documents_uploaded": 0,
        "questions_asked": 0,
        "total_queries": 0
    }

def increment_user_stats(username, stat_type):
    init_db()
    conn = get_db_connection()
    try:
        if stat_type == "case":
            conn.execute('UPDATE users SET cases_created = COALESCE(cases_created, 0) + 1 WHERE username = ?', (username,))
        elif stat_type == "document":
            conn.execute('UPDATE users SET documents_uploaded = COALESCE(documents_uploaded, 0) + 1 WHERE username = ?', (username,))
        elif stat_type == "question":
            conn.execute('UPDATE users SET questions_asked = COALESCE(questions_asked, 0) + 1, total_queries = COALESCE(total_queries, 0) + 1 WHERE username = ?', (username,))
        conn.commit()
    except Exception as e:
        print(f"Error updating user stats: {e}")
    finally:
        conn.close()

def save_session_history(user_id, session_type, case_id=None, question=None, answer=None):
    conn = get_db_connection()
    try:
        conn.execute('''
            INSERT INTO session_history (user_id, session_type, case_id, question, answer)
            VALUES (?, ?, ?, ?, ?)
        ''', (user_id, session_type, case_id, question, answer))
        conn.commit()
    except Exception as e:
        print(f"Error saving session history: {e}")
    finally:
        conn.close()

def get_user_session_history(user_id, limit=50):
    conn = get_db_connection()
    try:
        history = conn.execute('''
            SELECT session_type, case_id, question, answer, timestamp
            FROM session_history
            WHERE user_id = ?
            ORDER BY timestamp DESC
            LIMIT ?
        ''', (user_id, limit)).fetchall()
        return [dict(row) for row in history]
    except Exception as e:
        print(f"Error getting session history: {e}")
        return []
    finally:
        conn.close()

# Initialize database on import
init_db()
