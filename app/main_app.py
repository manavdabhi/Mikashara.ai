# app/main_app.py
import sys
from pathlib import Path

# Add project root directory to sys.path so 'app' and 'backend' packages are always discoverable
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import streamlit as st

def main():
    st.set_page_config(
        page_title="Mitakshara.ai",
        page_icon="⚖️",
        layout="wide",
        initial_sidebar_state="expanded"
    )

    # Session State Initialization
    for k, v in {
        "logged_in": False,
        "current_user": None,
        "user_id": None,
        "active_case_id": None,
        "active_case_name": None,
        "page": "login",
    }.items():
        st.session_state.setdefault(k, v)

    # ---- Sidebar ----
    st.sidebar.title("User Information")
    if st.session_state.logged_in:
        st.sidebar.success(f"Logged in as {st.session_state.current_user}")
        if st.sidebar.button("🏠 Back to Dashboard", key="sidebar_back_dashboard", use_container_width=True):
            st.session_state.page = "dashboard"
            st.rerun()
        st.markdown(
            """<style>
            div[data-testid="st-key-sidebar_back_dashboard"] button {
                background-color: #c62828; border-color: #c62828; color: white;
            }
            div[data-testid="st-key-sidebar_back_dashboard"] button:hover {
                background-color: #a51f1f; border-color: #a51f1f; color: white;
            }
            </style>""",
            unsafe_allow_html=True,
        )
    else:
        st.sidebar.info("Guest")

    st.sidebar.divider()
    
    # Persistent Sidebar with Case selection & health indicators
    render_sidebar()

    # Chat History and Settings in sidebar
    if st.session_state.logged_in:
        st.sidebar.divider()
        if st.sidebar.button("🕘 Chat History", use_container_width=True):
            st.session_state.page = "chat_history"
            st.rerun()
        
        if st.sidebar.button("⚙️ Settings", use_container_width=True):
            st.session_state.page = "settings"
            st.rerun()

        for _ in range(3):
            st.sidebar.write("")
            
        if st.sidebar.button("🚪 Logout", use_container_width=True):
            st.session_state.logged_in = False
            st.session_state.current_user = None
            st.session_state.user_id = None
            st.session_state.active_case_id = None
            st.session_state.active_case_name = None
            st.session_state.page = "login"
            st.rerun()

    # -----------------------------
    # Page Routing
    # -----------------------------
    page = st.session_state.page

    if page in ["login", "signup", "welcome", "auth"]:
        render_auth()
    elif page == "dashboard":
        render_dashboard()
    elif page == "upload_cases":
        render_upload_cases()
    elif page == "doc_qa":
        render_doc_qa()
    elif page == "statute_cross_ref":
        render_statute_cross_ref()
    elif page == "document_library":
        render_document_library()
    elif page == "chat_history":
        render_chat_history()
    elif page == "settings":
        render_settings()
    else:
        st.error(f"Unknown page: {page}")

    if st.session_state.logged_in and page in {
        "upload_cases", "doc_qa", "statute_cross_ref", "document_library", "chat_history", "settings"
    }:
        st.divider()
        if st.button("🏠 Back to Dashboard", key="back_to_dashboard_bottom", type="primary", use_container_width=True):
            st.session_state.page = "dashboard"
            st.rerun()
        st.markdown(
            """<style>
            div[data-testid="st-key-back_to_dashboard_bottom"] button,
            div[data-testid="st-key-sidebar_back_dashboard"] button {
                background-color: #c62828; border-color: #c62828; color: white;
            }
            div[data-testid="st-key-back_to_dashboard_bottom"] button:hover,
            div[data-testid="st-key-sidebar_back_dashboard"] button:hover {
                background-color: #a51f1f; border-color: #a51f1f; color: white;
            }
            </style>""",
            unsafe_allow_html=True,
        )

# ---- Consolidated from auth.py ----
import os
import streamlit as st
import requests

API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")

def create_user(username, password):
    try:
        response = requests.post(
            f"{API_BASE_URL}/api/auth/signup",
            json={"username": username, "password": password},
            timeout=5
        )
        data = response.json()
        if not response.ok:
            return False, data.get("detail", data.get("message", "Signup failed."))
        return data.get("success", False), data.get("message", "Unknown response.")
    except requests.exceptions.ConnectionError:
        return False, "⚠️ FastAPI backend is not running. Please start the backend server."
    except Exception as e:
        return False, f"Connection error: {e}"

def authenticate_user(username, password):
    try:
        response = requests.post(
            f"{API_BASE_URL}/api/auth/login",
            json={"username": username, "password": password},
            timeout=5
        )
        data = response.json()
        if not response.ok:
            return False, data.get("detail", data.get("message", "Login failed."))
        if data.get("success"):
            # Return user data including user_id
            return True, {"id": data.get("user_id"), "username": data.get("username")}
        return False, data.get("message", "Unknown response.")
    except requests.exceptions.ConnectionError:
        return False, "⚠️ FastAPI backend is not running. Please start the backend server."
    except Exception as e:
        return False, f"Connection error: {e}"

def get_user_stats(username):
    """Fetch user-specific usage statistics from FastAPI."""
    if not username:
        return {"cases_created": 0, "documents_uploaded": 0, "questions_asked": 0, "total_queries": 0}
    try:
        response = requests.get(f"{API_BASE_URL}/api/users/stats/{username}", timeout=3)
        if response.status_code == 200:
            data = response.json()
            if data.get("success"):
                return data
        return {"cases_created": 0, "documents_uploaded": 0, "questions_asked": 0, "total_queries": 0}
    except Exception:
        return {"cases_created": 0, "documents_uploaded": 0, "questions_asked": 0, "total_queries": 0}

def render_auth():
    """Centered card layout with Login and Sign Up tabs using native Streamlit components."""
    col_left, col_center, col_right = st.columns([1, 1.8, 1])

    with col_center:
        st.title("⚖️ Mitakshara.ai")
        st.caption("Offline Legal Document Q&A and Statute Cross-Reference Assistant")

        with st.container(border=True):
            tab_login, tab_signup = st.tabs(["🔐 Login", "📝 Sign Up"])

            with tab_login:
                st.subheader("Welcome Back")
                u = st.text_input("Username", key="auth_login_u")
                p = st.text_input("Password", type="password", key="auth_login_p")
                
                if st.button("Log In", key="btn_login", type="primary", use_container_width=True):
                    if not u or not p:
                        st.error("Please enter both username and password.")
                    else:
                        success, result = authenticate_user(u, p)
                        if success:
                            st.session_state.logged_in = True
                            st.session_state.current_user = u
                            st.session_state.user_id = result['id']
                            st.session_state.active_case_id = None
                            st.session_state.active_case_name = None
                            st.session_state.page = "dashboard"
                            st.rerun()
                        else:
                            st.error(result)

            with tab_signup:
                st.subheader("Create an Account")
                su_u = st.text_input("Choose Username", key="auth_signup_u")
                su_p = st.text_input("Choose Password", type="password", key="auth_signup_p")
                su_c = st.text_input("Confirm Password", type="password", key="auth_signup_c")

                if st.button("Register Account", key="btn_signup", type="primary", use_container_width=True):
                    if not su_u:
                        st.error("Username is required.")
                    elif not su_p:
                        st.error("Password is required.")
                    elif su_p != su_c:
                        st.error("Passwords do not match.")
                    else:
                        success, msg = create_user(su_u, su_p)
                        if success:
                            st.success(f"{msg} You can now switch to the Login tab.")
                        else:
                            st.error(msg)

def get_user_stats_for_ui(username):
    """Fetch user-specific usage statistics for UI display."""
    return get_user_stats(username)

# Backward compatibility aliases
def render_welcome():
    render_auth()

def render_login():
    render_auth()

def render_signup():
    render_auth()

# ---- Consolidated from sidebar.py ----
import streamlit as st
from app.api_client import get_health


def render_sidebar():
    """Render shared navigation and backend health indicators."""
    with st.sidebar:
        st.title("⚖️ Mitakshara.ai")
        st.caption("Offline Document Q&A & Statutes")
        st.divider()

        health = get_health()
        if health.get("status") == "online":
            if health.get("ollama", {}).get("connected"):
                st.success("🟢 Ollama & Backend: Online", icon="✅")
            else:
                st.warning("🟡 Backend: Online, Ollama: Disconnected", icon="⚠️")
        else:
            st.error("🔴 Backend: Offline (Run backend server)", icon="❌")

        st.divider()
        st.markdown(
            """<div style='font-size: 0.8em; color: #888;'>
            🔒 <b>Privacy Guarantee</b><br>
            All documents & embeddings are stored offline. Zero external API calls.
            </div>""",
            unsafe_allow_html=True,
        )

# ---- Consolidated from dashboard.py ----
import streamlit as st
from app.api_client import get_cases, get_chat_history, get_health, create_case


def render_dashboard():
    if not st.session_state.logged_in:
        st.warning("Please login first.")
        st.stop()

    username = st.session_state.current_user
    st.title("Mitakshara.ai")
    st.success(f"Welcome back, {username}!")
    st.markdown(
        "Your private workspace for reviewing legal documents, asking questions with page-level citations, "
        "and exploring related statutory provisions. Create or select a case below to get started."
    )

    cases = get_cases(username)
    case_options = {c["id"]: f"{c['name']} ({c['document_count']} docs)" for c in cases}
    st.subheader("Active Case")
    if case_options:
        case_ids = list(case_options)
        current_id = st.session_state.get("active_case_id")
        selected_id = st.selectbox(
            "Select Case:", case_ids,
            index=case_ids.index(current_id) if current_id in case_ids else 0,
            format_func=lambda case_id: case_options[case_id],
            key="dashboard_case_select",
        )
        selected_case = next(c for c in cases if c["id"] == selected_id)
        st.session_state.active_case_id = selected_id
        st.session_state.active_case_name = selected_case["name"]
    else:
        st.info("No cases created yet.")
        st.session_state.active_case_id = None
        st.session_state.active_case_name = None

    with st.expander("Create New Case"):
        with st.form("dashboard_create_case"):
            case_name = st.text_input("Case Name", placeholder="e.g. Mehta vs. ABC Corp")
            description = st.text_area("Description (optional)")
            submitted = st.form_submit_button("Create Case")
            if submitted:
                if not case_name.strip():
                    st.error("Case name is required.")
                else:
                    created = create_case(case_name.strip(), description.strip(), username)
                    if created:
                        st.session_state.active_case_id = created["id"]
                        st.session_state.active_case_name = created["name"]
                        st.rerun()
                    st.error("Could not create case. Please check that the backend is running.")

    st.divider()
    st.subheader("Features & Legal Tools")
    tools = [
        ("Upload & Cases", "Upload PDFs and manage your case documents.", "upload_cases", "Open Upload & Cases"),
        ("Document Q&A", "Ask questions about documents with page citations and statute references.", "doc_qa", "Open Document Q&A"),
        ("Statute Cross-Reference", "Search and cross-reference legal provisions.", "statute_cross_ref", "Open Statute Cross-Reference"),
        ("Document Library", "Browse uploaded documents and extracted text.", "document_library", "Open Document Library"),
    ]
    for row in (tools[:2], tools[2:]):
        columns = st.columns(2)
        for column, (title, description, page, button) in zip(columns, row):
            with column, st.container(border=True):
                st.subheader(title)
                st.write(description)
                if st.button(button, key=f"nav_{page}", type="primary", use_container_width=True):
                    st.session_state.page = page
                    st.rerun()


# ---- Consolidated from upload_cases.py ----
# app/upload_cases.py
import streamlit as st
from app.api_client import get_cases, create_case, delete_case, upload_pdf, get_case_documents, delete_document

def render_upload_cases():
    if not st.session_state.logged_in:
        st.warning("⚠ Please login first.")
        st.stop()

    st.title("📁 Case & Document Management")
    
    tab1, tab2 = st.tabs(["📂 Active Case & Documents", "➕ Manage / New Cases"])

    with tab1:
        active_case_id = st.session_state.get("active_case_id")
        active_case_name = st.session_state.get("active_case_name")

        if not active_case_id:
            st.warning("Please select or create an active case from the sidebar first.")
            return

        st.subheader(f"Active Case: {active_case_name} (ID: {active_case_id})")

        # Upload section
        with st.container(border=True):
            st.markdown("### Upload Legal Documents (PDF)")
            st.write("Supports standard text-based PDFs and scanned filings (via OCR fallback).")
            uploaded_files = st.file_uploader(
                "Select one or more PDF files",
                type=["pdf"],
                accept_multiple_files=True,
                key="case_doc_uploader"
            )

            if st.button("Process & Index Documents", type="primary"):
                if uploaded_files:
                    for uploaded_file in uploaded_files:
                        with st.status(f"Processing '{uploaded_file.name}'...", expanded=True) as status:
                            st.write("Extracting PDF pages & checking OCR...")
                            file_bytes = uploaded_file.read()
                            st.write("Generating clause-aware chunks & embeddings...")
                            username = st.session_state.get("current_user")
                            result = upload_pdf(active_case_id, file_bytes, uploaded_file.name, username)
                            if "error" in result:
                                status.update(label=f"Failed to process '{uploaded_file.name}'", state="error")
                                st.error(result["error"])
                            else:
                                p_cnt = result.get("page_count", 0)
                                c_cnt = result.get("chunks_count", 0)
                                status.update(
                                    label=f"Indexed '{uploaded_file.name}' ({p_cnt} pages, {c_cnt} chunks)!",
                                    state="complete"
                                )
                    st.success("All selected files processed!")
                    st.rerun()
                else:
                    st.warning("Please select at least one PDF file first.")

        st.divider()

        # Existing documents in case
        st.subheader("Indexed Documents in this Case")
        username = st.session_state.current_user
        docs = get_case_documents(active_case_id, username)
        if docs:
            for doc in docs:
                with st.container(border=True):
                    c1, c2, c3, c4 = st.columns([4, 2, 2, 2])
                    with c1:
                        st.markdown(f"📄 **{doc['filename']}**")
                    with c2:
                        st.caption(f"{doc['page_count']} Pages | {doc['chunk_count']} Chunks")
                    with c3:
                        st.caption(f"Uploaded: {str(doc['upload_timestamp'])[:10]}")
                    with c4:
                        if st.button("🗑️ Delete", key=f"del_doc_{doc['id']}"):
                            delete_document(doc['id'], username)
                            st.rerun()
        else:
            st.info("No documents uploaded to this case yet.")

    with tab2:
        st.subheader("All Cases")
        username = st.session_state.current_user
        cases = get_cases(username)
        if cases:
            for c in cases:
                with st.container(border=True):
                    c1, c2, c3 = st.columns([5, 3, 2])
                    with c1:
                        st.markdown(f"**{c['name']}**")
                        if c.get("description"):
                            st.write(c["description"])
                    with c2:
                        st.write(f"Documents: {c.get('document_count', 0)}")
                    with c3:
                        if st.button("Delete Case", key=f"del_case_{c['id']}"):
                            delete_case(c["id"], username)
                            if st.session_state.get("active_case_id") == c["id"]:
                                st.session_state["active_case_id"] = None
                                st.session_state["active_case_name"] = None
                            st.rerun()
        else:
            st.info("No cases created yet.")

# ---- Consolidated from doc_qa.py ----
# app/doc_qa.py
import streamlit as st
from app.api_client import query_case, get_case_documents, get_chat_history

def render_doc_qa():
    if not st.session_state.logged_in:
        st.warning("⚠ Please login first.")
        st.stop()

    st.title("💬 Legal Document Q&A")
    
    active_case_id = st.session_state.get("active_case_id")
    active_case_name = st.session_state.get("active_case_name")

    if not active_case_id:
        st.warning("⚠️ No active case selected! Please choose or create a case in the sidebar before asking questions.")
        return

    st.caption(f"Currently querying active case: **{active_case_name}**")

    # Options Row
    c1, c2, c3 = st.columns([3, 2, 2])
    with c1:
        username = st.session_state.current_user
        docs = get_case_documents(active_case_id, username)
        doc_options = {0: "All Documents in Case"}
        for d in docs:
            doc_options[d["id"]] = d["filename"]

        selected_doc_id = st.selectbox(
            "Document Scope:",
            options=list(doc_options.keys()),
            format_func=lambda x: doc_options[x]
        )
    with c2:
        include_statutes = st.checkbox("Cross-Reference Statutes", value=True, help="Includes relevant provisions from Contract Act, Arbitration Act, IT Act, etc.")
    with c3:
        top_k = st.slider("Top Chunks Retrieved", min_value=2, max_value=8, value=4)

    # Initialize session chat messages for UI
    session_key = f"chat_messages_{active_case_id}"
    if session_key not in st.session_state:
        # Load from DB history
        db_history = get_chat_history(st.session_state.current_user, case_id=active_case_id)
        initial_msgs = []
        for h in reversed(db_history):
            initial_msgs.append({
                "role": "user",
                "content": h["question"]
            })
            initial_msgs.append({
                "role": "assistant",
                "content": h["answer"],
                "citations": h.get("citations", {})
            })
        st.session_state[session_key] = initial_msgs

    # Display chat message history
    for msg in st.session_state[session_key]:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("citations"):
                render_citations_expander(msg["citations"])

    # Use a regular form instead of Streamlit's fixed-bottom chat input so the
    # page footer and navigation remain after all tool content in document flow.
    with st.form("legal_question_form", clear_on_submit=True):
        prompt = st.text_input("Ask a legal question about the uploaded documents...")
        submitted = st.form_submit_button("Send question", type="primary")

    if submitted and prompt.strip():
        # 1. Render user message
        st.session_state[session_key].append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        # 2. Query Backend
        with st.chat_message("assistant"):
            with st.spinner("Analyzing document clauses & searching legal context..."):
                doc_id_arg = selected_doc_id if selected_doc_id != 0 else None
                username = st.session_state.get("current_user")
                response = query_case(
                    question=prompt,
                    case_id=active_case_id,
                    document_id=doc_id_arg,
                    include_statutes=include_statutes,
                    top_k=top_k,
                    username=username
                )

                answer = response.get("answer", "No answer received.")
                st.markdown(answer)

                citations_data = {
                    "document_citations": response.get("document_citations", []),
                    "statute_citations": response.get("statute_citations", [])
                }
                render_citations_expander(citations_data)

                # Append assistant message to session state
                st.session_state[session_key].append({
                    "role": "assistant",
                    "content": answer,
                    "citations": citations_data
                })

def render_citations_expander(citations: dict):
    doc_cits = citations.get("document_citations", [])
    stat_cits = citations.get("statute_citations", [])

    if not doc_cits and not stat_cits:
        return

    with st.expander("🔍 View Cited Source Passages & Statutory Authority", expanded=False):
        if doc_cits:
            st.markdown("#### 📄 Document Sources")
            for i, doc in enumerate(doc_cits, 1):
                score = doc.get("similarity_score", 0.0)
                st.markdown(
                    f"**Source #{i}: {doc.get('filename')} (Page {doc.get('page_number')})** `Similarity: {score}`"
                )
                st.info(doc.get("chunk_text", "").strip())

        if stat_cits:
            st.markdown("#### ⚖️ Statutory Authority (Cross-Reference)")
            for j, stat in enumerate(stat_cits, 1):
                sec = stat.get("section", "")
                act = stat.get("act_name", "")
                title = stat.get("title", "")
                st.markdown(f"**Authority #{j}: {act} — {sec}: {title}**")
                st.success(stat.get("content", "").strip())

# ---- Consolidated from statute_cross_ref.py ----
# app/statute_cross_ref.py
import streamlit as st
from app.api_client import search_statutes, cross_reference_statute

def render_statute_cross_ref():
    if not st.session_state.logged_in:
        st.warning("⚠ Please login first.")
        st.stop()

    st.title("📖 Statute Cross-Reference & Legal Search")
    st.markdown("Search statutory legal acts or perform reverse lookups from legal provisions to uploaded case clauses.")
    
    active_case_id = st.session_state.get("active_case_id")
    active_case_name = st.session_state.get("active_case_name")

    query = st.text_input(
        "Search legal provisions (e.g., 'breach of contract damages', 'electronic records admissibility', 'restraint of trade'):",
        placeholder="Type a legal query or provision..."
    )

    if query:
        with st.spinner("Searching statute vector index..."):
            statutes = search_statutes(query=query, top_k=6)

        if statutes:
            st.subheader(f"Found {len(statutes)} Relevant Statute Provisions:")
            for s in statutes:
                with st.container(border=True):
                    sec = s.get("section", "")
                    act = s.get("act_name", "")
                    title = s.get("title", "")
                    sim = s.get("similarity_score", 0.0)

                    st.markdown(f"### {act} — {sec}")
                    if title:
                        st.caption(f"**Title:** {title} | *Match Score: {sim}*")

                    st.info(s.get("content", ""))

                    # Reverse lookup button
                    if active_case_id:
                        if st.button(f"🔗 Find Related Clauses in Case '{active_case_name}'", key=f"rev_{s.get('statute_id')}"):
                            with st.spinner("Scanning active case documents for matching clauses..."):
                                matches = cross_reference_statute(statute_text=s.get("content", ""), username=st.session_state.current_user, case_id=active_case_id)
                                if matches:
                                    st.markdown(f"**Found {len(matches)} matching clauses in case documents:**")
                                    for m in matches:
                                        st.markdown(f"• **{m['filename']} (Page {m['page_number']})**")
                                        st.write(m['chunk_text'])
                                else:
                                    st.warning("No closely matching clauses found in current case documents.")
                    else:
                        st.caption("ℹ️ Select an active case in the sidebar to run reverse clause matching.")
        else:
            st.warning("No matching statute provisions found.")

# ---- Consolidated from document_library.py ----
# app/document_library.py
import streamlit as st
from app.api_client import get_case_documents, get_document_details

def render_document_library():
    if not st.session_state.logged_in:
        st.warning("⚠ Please login first.")
        st.stop()

    st.title("📚 Document Library & Page Inspector")
    st.markdown("Inspect extracted text, examine OCR quality, and perform literal keyword searches across documents.")
    
    active_case_id = st.session_state.get("active_case_id")
    active_case_name = st.session_state.get("active_case_name")

    if not active_case_id:
        st.warning("Please select an active case from the dashboard first.")
        return

    username = st.session_state.current_user
    docs = get_case_documents(active_case_id, username)
    if not docs:
        st.info("No documents uploaded to this case yet.")
        return

    doc_options = {d["id"]: f"{d['filename']} ({d['page_count']} pages)" for d in docs}
    selected_doc_id = st.selectbox(
        "Select Document to inspect:",
        options=list(doc_options.keys()),
        format_func=lambda x: doc_options[x]
    )

    if selected_doc_id:
        doc_details = get_document_details(selected_doc_id, username)
        if doc_details:
            st.markdown(f"### {doc_details['filename']}")
            st.caption(f"Total Pages: {doc_details['page_count']} | Uploaded: {str(doc_details['upload_timestamp'])[:19]}")

            # Literal Keyword Search in document
            search_term = st.text_input("🔍 Quick Keyword / Phrase Search (Ctrl+F style):", placeholder="e.g. indemnity, liability, termination")
            
            raw_text = doc_details.get("extracted_text") or ""
            
            if search_term:
                occurrences = raw_text.lower().count(search_term.lower())
                st.info(f"Found {occurrences} occurrence(s) of '{search_term}'.")

            # Document Viewer
            st.subheader("Extracted Document Content")
            st.text_area(
                "Document Text",
                value=raw_text,
                height=500,
                disabled=True
            )

# ---- Consolidated from chat_history.py ----
# app/chat_history.py
import streamlit as st
from app.api_client import get_chat_history

def render_chat_history():
    if not st.session_state.logged_in:
        st.warning("⚠ Please login first.")
        st.stop()

    st.title("🕘 Chat & Query History")
    st.markdown("Review historical Q&A interactions and verify cited source passages.")
    
    # Get case-specific history from backend
    active_case_id = st.session_state.get("active_case_id")
    filter_by_active = st.checkbox("Filter by Active Case only", value=bool(active_case_id))

    case_filter_id = active_case_id if filter_by_active else None
    history = get_chat_history(st.session_state.current_user, case_id=case_filter_id)

    if not history:
        st.info("No query history recorded yet.")
        return

    st.write(f"Total interactions: {len(history)}")

    # Export markdown report button
    report_text = "# Mitakshara.ai - Consultation & Query Report\n\n"
    for item in history:
        report_text += f"### Q: {item['question']}\n\n**A:** {item['answer']}\n\n"
        cits = item.get("citations") or {}
        doc_cits = cits.get("document_citations") or []
        if doc_cits:
            report_text += "#### Document Sources:\n"
            for d in doc_cits:
                report_text += f"- **{d.get('filename')} (Page {d.get('page_number')})**: {d.get('chunk_text', '').strip()}\n"
        report_text += f"\n*Timestamp: {item.get('timestamp')}*\n\n---\n\n"

    st.download_button(
        label="📥 Export Q&A History Report (Markdown)",
        data=report_text,
        file_name="mitakshara_ai_report.md",
        mime="text/markdown"
    )

    st.divider()

    for item in history:
        with st.container(border=True):
            st.markdown(f"#### ❓ {item['question']}")
            st.markdown(f"**Answer:** {item['answer']}")
            st.caption(f"Case ID: {item.get('case_id')} | Time: {str(item.get('timestamp'))[:19]}")

            cits = item.get("citations") or {}
            doc_cits = cits.get("document_citations", [])
            stat_cits = cits.get("statute_citations", [])

            if doc_cits or stat_cits:
                with st.expander("View Stored Sources & Citations"):
                    if doc_cits:
                        st.markdown("**Document Passages:**")
                        for d in doc_cits:
                            st.markdown(f"- *{d.get('filename')} (p. {d.get('page_number')})*: {d.get('chunk_text', '')}")
                    if stat_cits:
                        st.markdown("**Statute References:**")
                        for s in stat_cits:
                            st.markdown(f"- *{s.get('act_name')} ({s.get('section')})*: {s.get('content', '')}")

# ---- Consolidated from settings.py ----
# app/settings.py
import streamlit as st
import os
from app.api_client import get_health, update_model_settings

def render_settings():
    if not st.session_state.logged_in:
        st.warning("⚠ Please login first.")
        st.stop()

    st.title("⚙️ System Configuration & Diagnostics")
    st.markdown("Inspect local hardware runtime, Ollama model availability, and retrieval configurations.")
    
    health = get_health()

    st.subheader("1. Ollama & LLM Status")
    with st.container(border=True):
        if health.get("status") == "online":
            ollama_info = health.get("ollama", {})
            models = ollama_info.get("models", [])
            active_llm = ollama_info.get("active_llm_model", "Not set")
            active_embed = ollama_info.get("active_embed_model", "Not set")

            c1, c2 = st.columns(2)
            with c1:
                st.write(f"**Ollama Connected:** {'✅ Yes' if ollama_info.get('connected') else '❌ No'}")
                st.write(f"**LLM Model (`{active_llm}`):** {'✅ Available' if ollama_info.get('llm_available') else '⚠️ Not found locally'}")
                st.write(f"**Embedding Model (`{active_embed}`):** {'✅ Available' if ollama_info.get('embed_available') else '⚠️ Not found locally'}")
            with c2:
                st.write("**Installed Ollama Models:**")
                st.code("\n".join(models) or "None detected")

            st.divider()
            st.markdown("**Select Ollama Models**")
            if models:
                llm_options = models if active_llm in models else [active_llm] + models
                embed_options = models if active_embed in models else [active_embed] + models

                mc1, mc2 = st.columns(2)
                with mc1:
                    selected_llm = st.selectbox(
                        "Chat / LLM Model",
                        options=llm_options,
                        index=llm_options.index(active_llm),
                    )
                with mc2:
                    selected_embed = st.selectbox(
                        "Embedding Model",
                        options=embed_options,
                        index=embed_options.index(active_embed),
                    )

                if st.button("💾 Save Model Selection", type="primary"):
                    result = update_model_settings(llm_model=selected_llm, embed_model=selected_embed)
                    if result.get("success"):
                        st.success(f"Updated models → LLM: `{result.get('llm_model')}`, Embed: `{result.get('embed_model')}`")
                        st.rerun()
                    else:
                        st.error(f"Failed to update models: {result.get('error', 'Unknown error')}")
            else:
                st.info("No local Ollama models detected. Pull a model using `ollama pull <model-name>` and refresh.")
        else:
            st.error("Backend is currently offline. Ensure FastAPI is running on port 8000.")

    st.subheader("2. Retrieval & Privacy Parameters")
    with st.container(border=True):
        st.write("**Runtime Mode:** Local Ollama (runs on CPU or any available GPU)")
        st.write("**Data Locality:** Local SQLite + Persistent ChromaDB (Zero Cloud Transmission)")
        st.write("**OCR Fallback:** Enabled (via PyMuPDF & Tesseract for low-density text pages)")
        st.write("**Default Chunk Size:** 800 characters with 150 character overlap + Clause-Aware markers")

    st.subheader("3. Project Setup Commands")
    with st.expander("Show Terminal Launch Commands"):
        st.code("""
# Start Backend
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload

# Start Streamlit UI
streamlit run app/main_app.py
        """, language="bash")

if __name__ == "__main__":
    main()