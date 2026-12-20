import os
import requests
import streamlit as st
from typing import List, Dict, Any, Optional

API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000")

@st.cache_data(ttl=10, show_spinner=False)
def get_health() -> Dict[str, Any]:
    try:
        res = requests.get(f"{API_BASE_URL}/health", timeout=5)
        return res.json()
    except Exception as e:
        return {"status": "offline", "error": str(e)}

def update_model_settings(llm_model: Optional[str] = None, embed_model: Optional[str] = None) -> Dict[str, Any]:
    try:
        payload = {}
        if llm_model:
            payload["llm_model"] = llm_model
        if embed_model:
            payload["embed_model"] = embed_model
        res = requests.post(f"{API_BASE_URL}/settings/models", json=payload, timeout=10)
        if res.status_code == 200:
            get_health.clear()
            return res.json()
        return {"success": False, "error": res.text}
    except Exception as e:
        return {"success": False, "error": str(e)}

def get_cases(username: str) -> List[Dict[str, Any]]:
    try:
        res = requests.get(f"{API_BASE_URL}/cases", params={"username": username}, timeout=10)
        if res.status_code == 200:
            return res.json()
        return []
    except Exception:
        return []

def create_case(name: str, description: str = "", username: Optional[str] = None) -> Optional[Dict[str, Any]]:
    try:
        params = {}
        if username:
            params["username"] = username
        
        res = requests.post(
            f"{API_BASE_URL}/cases",
            json={"name": name, "description": description},
            params=params,
            timeout=10
        )
        if res.status_code == 200:
            return res.json()
        return None
    except Exception:
        return None

def delete_case(case_id: int, username: str) -> bool:
    try:
        res = requests.delete(f"{API_BASE_URL}/cases/{case_id}", params={"username": username}, timeout=10)
        return res.status_code == 200
    except Exception:
        return False

def upload_pdf(case_id: int, file_bytes: bytes, filename: str, username: Optional[str] = None) -> Dict[str, Any]:
    try:
        files = {"file": (filename, file_bytes, "application/pdf")}
        params = {"case_id": case_id}
        if username:
            params["username"] = username
        
        res = requests.post(f"{API_BASE_URL}/upload", files=files, params=params, timeout=120)
        if res.status_code == 200:
            return res.json()
        return {"error": res.text}
    except Exception as e:
        return {"error": str(e)}

def get_case_documents(case_id: int, username: str) -> List[Dict[str, Any]]:
    try:
        res = requests.get(f"{API_BASE_URL}/cases/{case_id}/documents", params={"username": username}, timeout=10)
        if res.status_code == 200:
            return res.json()
        return []
    except Exception:
        return []

def get_document_details(document_id: int, username: str) -> Optional[Dict[str, Any]]:
    try:
        res = requests.get(f"{API_BASE_URL}/documents/{document_id}", params={"username": username}, timeout=10)
        if res.status_code == 200:
            return res.json()
        return None
    except Exception:
        return None

def delete_document(document_id: int, username: str) -> bool:
    try:
        res = requests.delete(f"{API_BASE_URL}/documents/{document_id}", params={"username": username}, timeout=10)
        return res.status_code == 200
    except Exception:
        return False

def query_case(
    question: str,
    case_id: Optional[int] = None,
    document_id: Optional[int] = None,
    include_statutes: bool = True,
    top_k: int = 4,
    username: Optional[str] = None
) -> Dict[str, Any]:
    try:
        payload = {
            "question": question,
            "case_id": case_id,
            "document_id": document_id,
            "include_statutes": include_statutes,
            "top_k": top_k
        }
        params = {}
        if username:
            params["username"] = username
        
        res = requests.post(f"{API_BASE_URL}/query", json=payload, params=params, timeout=90)
        if res.status_code == 200:
            return res.json()
        try:
            error_body = res.json()
            message = error_body.get("detail") or error_body.get("message") or res.text
        except ValueError:
            message = res.text
        return {"answer": f"API Error ({res.status_code}): {message}", "document_citations": [], "statute_citations": []}
    except Exception as e:
        return {"answer": f"Request failed: {str(e)}", "document_citations": [], "statute_citations": []}

def get_chat_history(username: str, case_id: Optional[int] = None) -> List[Dict[str, Any]]:
    try:
        url = f"{API_BASE_URL}/history"
        params = {"username": username}
        if case_id:
            params["case_id"] = case_id
        res = requests.get(url, params=params, timeout=10)
        if res.status_code == 200:
            return res.json()
        return []
    except Exception:
        return []

def search_statutes(query: str, top_k: int = 5) -> List[Dict[str, Any]]:
    try:
        res = requests.get(f"{API_BASE_URL}/statutes/search?query={query}&top_k={top_k}", timeout=15)
        if res.status_code == 200:
            return res.json()
        return []
    except Exception:
        return []

def cross_reference_statute(statute_text: str, username: str, case_id: Optional[int] = None) -> List[Dict[str, Any]]:
    try:
        payload = {"statute_text": statute_text, "case_id": case_id}
        res = requests.post(f"{API_BASE_URL}/statutes/cross-reference", json=payload, params={"username": username}, timeout=20)
        if res.status_code == 200:
            return res.json().get("matches", [])
        return []
    except Exception:
        return []
