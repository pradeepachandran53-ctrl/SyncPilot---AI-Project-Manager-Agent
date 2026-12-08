import tempfile
import os
import streamlit as st
from dotenv import load_dotenv
from utils.gemini_client import analyze_meeting
from utils.jira_client import get_jira_issues, create_jira_issue
from utils.github_client import get_github_activity

load_dotenv()

try:
    from google import genai
except Exception:
    genai = None

st.set_page_config(page_title="SyncPilot - AI Project Manager Agent", layout="wide")

st.markdown("""
<style>
[data-testid="stFileUploader"] {
    width: 100% !important;
    max-width: 600px !important;
}
[data-testid="stFileUploader"] section {
    padding: 30px 20px !important;
    min-height: 150px !important;
    border-radius: 15px !important;
    border: 2px dashed #4A90D9 !important;
}
[data-testid="stFileUploader"] button {
    font-size: 20px !important;
    padding: 12px 30px !important;
    height: 55px !important;
    width: 200px !important;
    border-radius: 10px !important;
    background-color: #4A90D9 !important;
    color: white !important;
}
[data-testid="stFileUploader"] small {
    font-size: 16px !important;
}
section[data-testid="stSidebar"] [data-testid="stFileUploader"] section {
    padding: 25px 15px !important;
    min-height: 130px !important;
}
section[data-testid="stSidebar"] [data-testid="stFileUploader"] button {
    width: 100% !important;
    height: 50px !important;
    font-size: 18px !important;
}
</style>
""", unsafe_allow_html=True)

st.title("🤖 SyncPilot - AI Project Manager Agent")
st.caption("Meeting → AI Drafts → Project Manager Approval → Jira Sync | Banking Domain")

if "drafts" not in st.session_state: st.session_state.drafts = None
if "approved" not in st.session_state: st.session_state.approved = []
if "transcript_text" not in st.session_state: st.session_state.transcript_text = ""
if "uploader_key" not in st.session_state: st.session_state.uploader_key = 0
if "change_history" not in st.session_state: st.session_state.change_history = []
if "is_private" not in st.session_state: st.session_state.is_private = False
if "view_role" not in st.session_state: st.session_state.view_role = "Project Manager View"

def get_api_key():
    try:
        if hasattr(st, "secrets") and "GEMINI_API_KEY" in st.secrets:
            return st.secrets["GEMINI_API_KEY"]
    except Exception:
        pass
    return os.getenv("GEMINI_API_KEY")

def add_history(action, item):
    from datetime import datetime
    st.session_state.change_history.append({
        "time": datetime.now().strftime("%b %d, %I:%M %p"),
        "user": "Pradeepa (Project Manager)",
        "action": action,
        "item": item
    })

# ================= SIDEBAR =================
st.sidebar.header("1. Meeting Source")
st.session_state.view_role = st.sidebar.selectbox("👤 View As", ["Project Manager View", "Team View", "Sponsor View"], index=0)

st.session_state.is_private = st.sidebar.checkbox(
    "🔒 Mark this meeting as Private - AI will not read / Jira-ku pogadhu",
    value=False,
    help="Private meetings are never transcribed, never sent to Jira, and never shown to Sponsor."
)
if st.session_state.is_private:
    st.sidebar.warning("🔒 Private Meeting locked. AI + Jira disabled.")

source = st.sidebar.selectbox("Choose", ["Sample Meeting 1 - Banking", "Sample Meeting 2 - Banking", "Upload Transcript", "Paste Transcript"])
transcript = ""

if source == "Sample Meeting 1 - Banking":
    try:
        transcript = open("sample_data/meeting1.txt", encoding="utf-8").read()
    except Exception as e:
        st.error(f"meeting1.txt not found: {e}")
elif source == "Sample Meeting 2 - Banking":
    try:
        transcript = open("sample_data/meeting2.txt", encoding="utf-8").read()
    except Exception as e:
        st.error(f"meeting2.txt not found: {e}")
elif source == "Paste Transcript":
    transcript = st.sidebar.text_area("Paste here", height=200)
else:
    uploaded_file = st.sidebar.file_uploader(
        "Upload Meeting File",
        type=["txt", "mp3", "wav", "m4a", "mp4", "mov", "webm"],
        key=f"uploader_{st.session_state.uploader_key}",
        help="TXT or Zoom Video / Audio upload pannalam - 5GB per file"
    )
    if uploaded_file is not None:
        file_name = uploaded_file.name.lower()
        if file_name in ["requirements.txt", "requirements", ".env", "app.py", "app.py.txt"]:
            st.sidebar.error("❌ Thappu file! Meeting transcript mattum upload pannu.")
            st.stop()
        if uploaded_file.name.endswith(".txt"):
            transcript = uploaded_file.read().decode("utf-8")
            st.sidebar.success(f"TXT uploaded: {uploaded_file.name}")
            if len(transcript) < 50:
                st.sidebar.warning("⚠️ File romba chinna iruku.")
            elif "pypdf" in transcript.lower() and "pytesseract" in transcript.lower():
                st.sidebar.error("❌ Idhu requirements.txt maari iruku! Meeting transcript upload pannu.")
                st.stop()
        else:
            if st.session_state.is_private:
                st.sidebar.error("🔒 Private meeting - Transcription blocked.")
            else:
                st.sidebar.info("Zoom Video / Audio detect aayiduchu... Transcribing... konjam wait pannu")
                with tempfile.NamedTemporaryFile(delete=False, suffix="." + uploaded_file.name.split(".")[-1]) as tmp:
                    tmp.write(uploaded_file.read())
                    tmp_path = tmp.name
                try:
                    api_key = get_api_key()
                    if genai is None or not api_key:
                        st.sidebar.error("Gemini not configured. Secrets-la GEMINI_API_KEY check pannu")
                    else:
                        client = genai.Client(api_key=api_key)
                        myfile = client.files.upload(file=tmp_path)
                        result = client.models.generate_content(
                            model="gemini-3.5-flash-lite",
                            contents=[myfile, "Transcribe this full meeting conversation word by word. Identify speakers as Priya, Rahul, etc if possible. Return only the transcript in English."]
                        )
                        transcript = result.text
                        st.session_state.transcript_text = transcript
                        st.sidebar.success("Transcription Done!")
                        st.sidebar.text_area("Transcribed Transcript", transcript, height=200)
                except Exception as e:
                    st.sidebar.error(f"Transcription failed: {e}")
                finally:
                    try:
                        os.unlink(tmp_path)
                    except Exception:
                        pass
    if st.sidebar.button("🗑️ Clear Upload & Start New"):
        st.session_state.uploader_key += 1
        st.session_state.drafts = None
        st.session_state.approved = []
        st.session_state.transcript_text = ""
        st.rerun()

github_repo = st.sidebar.text_input("GitHub Repo", "pradeepa/point-one-zero")
st.sidebar.info("Jira Project: SCRUM | Jira URL: pradeepachandran53.atlassian.net")

if st.session_state.transcript_text and source == "Upload Transcript":
    transcript = st.session_state.transcript_text
if transcript:
    with st.expander("📄 Transcript Preview - Click to see what AI will read"):
        st.text(transcript[:2000])

# ================= GENERATE =================
if st.button("✨ Generate Drafts with AI", type="primary"):
    if st.session_state.is_private:
        st.error("🔒 Private Meeting - AI reading blocked. Untick Private to continue.")
    elif not transcript:
        st.error("Transcript illaye! Sample select pannu / Upload pannu")
    elif not get_api_key():
        st.error("GEMINI_API_KEY Secrets-la illaye! Streamlit -> Manage app -> Settings -> Secrets-la add pannu")
    else:
        try:
            with st.spinner("AI reading meeting..."):
                st.session_state.drafts = analyze_meeting(transcript, get_api_key())
                add_history("Generated Drafts", source)
                st.success("Drafts Ready!")
        except Exception as e:
            st.error(f"AI Error: {e}")

# ================= REVIEW QUEUE =================
if st.session_state.drafts:
    d = st.session_state.drafts

    # --- TEAM VIEW: Mark Done Only ---
    if st.session_state.view_role == "Team View":
        st.header("👥 Team View - My Tasks")
        st.info("Team View - You can Mark Done in one tap. You cannot Approve to Jira. Only Project Manager can approve.")
        st.subheader("My Tasks")
        for i, item in enumerate(d.get("action_items", [])):
            task_name = item.get('task', '')
            owner = item.get('owner') or "Missing"
            due = item.get('due_date') or "Missing"
            status = item.get('status', 'Open')
            st.write(f"**{task_name}** - Owner: {owner} | Due: {due} | Status: {status}")
            st.caption(f"📄 Evidence: \"{item.get('evidence') or 'Transcript line not found'}\"")
            if status != "Done":
                if st.button(f"✅ Mark Done: {task_name}", key=f"team_done_{i}"):
                    item["status"] = "Done"
                    add_history("Marked Done by Team", task_name)
                    st.success(f"Done! {task_name}")
                    st.rerun()
            else:
                st.success("✅ Done - Synced from Jira / Team")
            st.divider()
        st.subheader("Decisions")
        for dec in d.get("decisions", []):
            st.write(f"• {dec}")
        st.stop()

    # --- SPONSOR VIEW: Summary Only ---
    if st.session_state.view_role == "Sponsor View":
        st.header("👀 Sponsor View - Summary Only")
        st.info("Sponsor View - Summary only. No private details, no Jira controls.")
        st.subheader("Minutes")
        st.write(d.get("minutes", ""))
        st.subheader("Decisions")
        for dec in d.get("decisions", []):
            st.write(f"• {dec}")
        st.stop()

    # --- PROJECT MANAGER VIEW: Approve Only ---
    st.header("📋 Review Queue - Project Manager Approval Required")
    st.warning("⚠️ Nothing goes to Jira without your approval!")

    st.subheader("⏰ Deadline Alerts")
    from datetime import date
    today = date.today()
    overdue_found = False
    for item in d.get("action_items", []):
        due = item.get("due_date", "")
        status = item.get("status", "Open")
        try:
            if due and len(due) >= 10 and due[:10] < str(today) and status != "Done":
                st.error(f"⚠️ OVERDUE: {item.get('task','')} - Due {due}, Owner: {item.get('owner') or 'Missing'}")
                overdue_found = True
        except Exception:
            pass
    if not overdue_found:
        st.success("✅ No overdue items. All deadlines on track.")

    st.subheader("Minutes")
    st.text_area("Edit Minutes", d.get("minutes", ""), height=80)

    st.subheader("Action Items - Approve to Sync to Jira")
    approved_tasks = [a.get('task', '') for a in st.session_state.approved]

    for i, item in enumerate(d.get("action_items", [])):
        task_name = item.get('task', '')
        owner = item.get('owner') or "Missing - Needs Project Manager to assign"
        due = item.get('due_date') or "Missing - Needs Project Manager to set date"
        evidence = item.get('evidence') or item.get('source') or "Transcript line not found"
        status = item.get('status', 'Open')
        st.markdown(f"**{task_name}**")
        st.write(f"**Owner:** {owner} | **Due:** {due} | **Priority:** {item.get('priority','')} | **Status:** {status}")
        st.caption(f"📄 Evidence: \"{evidence}\"")
        if status == "Done":
            st.success("✅ Done - Synced from Jira / Team")
        elif task_name in approved_tasks:
            st.success("✅ Approved")
        else:
            if st.button("✅ Approve", key=f"a{i}"):
                if st.session_state.is_private:
                    st.error("🔒 Private - Cannot sync to Jira")
                else:
                    try:
                        result = create_jira_issue(task_name)
                        if isinstance(result, dict) and result.get("duplicate"):
                            st.warning(f"Duplicate blocked! Already in Jira as {result.get('key')}: {task_name}")
                            add_history("Duplicate Blocked", task_name)
                        else:
                            st.success(f"Synced to Jira: {task_name}")
                            add_history("Approved & Synced to Jira", task_name)
                        st.session_state.approved.append(item)
                        st.rerun()
                    except Exception as e:
                        st.error(f"Jira Sync failed: {e}")
                        st.info("Demo mode: Approved locally")
                        add_history("Approved Locally (Jira failed)", task_name)
                        st.session_state.approved.append(item)
                        st.rerun()
        st.divider()

    st.subheader("Risks / Issues")
    for r in d.get("risks", []):
        st.error(f"**{r.get('risk', '')}** | Impact: {r.get('impact', '')} | Fix: {r.get('mitigation', '')}")

    st.subheader("Scope Changes")
    for s in d.get("scope_changes", []):
        st.info(f"**{s.get('change', '')}** | Impact: {s.get('impact', '')}")

    st.subheader("Decisions")
    for dec in d.get("decisions", []):
        st.write(f"• {dec}")

    # --- Jira Status Sync: Jira-la Done aana, App-la-yum Done ---
    st.subheader("🔄 Live Jira Issues - Two-Way Sync")
    st.caption("Jira-la ticket Done / Closed aana, inga automatic-a Done nu maaridum. Team thirumba Mark Done panna vendam.")
    try:
        issues = get_jira_issues()
        if issues:
            found = False
            for iss in issues:
                key = iss.get('key', 'No-Key')
                fields = iss.get('fields', {})
                summary = fields.get('summary', 'No summary')
                status = fields.get('status', {})
                status_name = status.get('name', '') if isinstance(status, dict) else ''
                if key != 'No-Key':
                    found = True
                    # Sync logic
                    if status_name.lower() in ["done", "closed", "resolved", "complete"]:
                        for item in d.get("action_items", []):
                            task = item.get('task', '')
                            if task and (task.lower() in summary.lower() or summary.lower() in task.lower()):
                                if item.get('status') != "Done":
                                    item["status"] = "Done"
                                    add_history(f"Auto-Synced from Jira ({key} -> Done)", task)
                        st.success(f"✅ {key}: {summary} - {status_name} → App-la Done aayiduchu!")
                    else:
                        st.write(f"• {key}: {summary} - {status_name}")
            if not found:
                st.write("Jira not connected yet / No issues - Demo mode")
        else:
            st.write("Jira not connected yet / No issues - Demo mode")
    except Exception as e:
        st.write(f"Jira connection issue: {e} - Showing Demo mode")

    st.subheader("GitHub Activity")
    try:
        for msg, author in get_github_activity(github_repo):
            st.write(f"• {msg} - by {author}")
    except Exception as e:
        st.write(f"GitHub issue: {e}")

    if st.session_state.approved:
        st.header("✅ Approved & Synced")
        for a in st.session_state.approved:
            st.write(f"✔️ {a.get('task', '')} -> Jira")

with st.expander("📜 Change History - Who changed what, when", expanded=False):
    if not st.session_state.change_history:
        st.info("No changes yet. Approve / Generate pannuna inga history varum.")
    for h in reversed(st.session_state.change_history):
        st.write(f"**{h['time']}** - {h['user']} - {h['action']}: {h['item']}")
