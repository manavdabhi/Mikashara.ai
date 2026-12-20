import sys
from pathlib import Path

# Add project root directory to sys.path
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from flask import Flask, jsonify, request
from app.user_db import create_user, authenticate_user, get_user_stats, increment_user_stats
from app.api_client import get_health

app = Flask(__name__)

@app.route('/api/status', methods=['GET'])
def get_status():
    """Get API status"""
    try:
        health = get_health()
        return jsonify({
            "status": "online",
            "backend_status": health.get("status", "unknown"),
            "ollama_connected": health.get("ollama", {}).get("connected", False)
        })
    except Exception as e:
        return jsonify({
            "status": "online",
            "backend_status": "unknown",
            "ollama_connected": False,
            "error": str(e)
        })

@app.route('/api/auth/signup', methods=['POST'])
def signup():
    """Register a new user"""
    data = request.get_json() or {}
    username = data.get('username', '').strip()
    password = data.get('password', '').strip()

    if not username or not password:
        return jsonify({"success": False, "message": "Username and password are required."}), 400

    success, message = create_user(username, password)
    if success:
        return jsonify({"success": True, "message": message})
    else:
        return jsonify({"success": False, "message": message}), 400

@app.route('/api/auth/login', methods=['POST'])
def login():
    """Authenticate a user"""
    data = request.get_json() or {}
    username = data.get('username', '').strip()
    password = data.get('password', '').strip()

    if not username or not password:
        return jsonify({"success": False, "message": "Username and password are required."}), 400

    success, result = authenticate_user(username, password)
    if success:
        return jsonify({
            "success": True, 
            "message": "Login successful.", 
            "username": username,
            "user_id": result['id']
        })
    else:
        return jsonify({"success": False, "message": result}), 401

@app.route('/api/users/stats/<username>', methods=['GET'])
def get_user_stats_endpoint(username):
    """Get user statistics"""
    stats = get_user_stats(username)
    return jsonify({
        "success": True,
        "cases_created": stats.get("cases_created", 0),
        "documents_uploaded": stats.get("documents_uploaded", 0),
        "questions_asked": stats.get("questions_asked", 0),
        "total_queries": stats.get("total_queries", 0)
    })

@app.route('/api/users/count', methods=['GET'])
def get_user_count():
    """Get total user count"""
    from app.user_db import get_db_connection
    try:
        conn = get_db_connection()
        count = conn.execute("SELECT COUNT(*) as count FROM users").fetchone()
        conn.close()
        return jsonify({"success": True, "user_count": count['count']})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

if __name__ == '__main__':
    print("[*] [Flask] Mitakshara.ai Auth API Server starting on http://127.0.0.1:5001")
    app.run(host='0.0.0.0', port=5001, debug=False)
