import tempfile
import os
import streamlit as st
from dotenv import load_dotenv
from utils.gemini_client import analyze_meeting
from utils.jira_client import get_jira_issues, create_jira_issue
from utils.github_client import get_github_activity

load_dotenv()

# New SDK - from google import genai
try:
    from google import genai
except Exception:
    genai = None

st.set_page_config(page_title="SyncPilot - AI Project Manager Agent", layout="wide")

# Upload button perusa aakanum - CSS
st.markdown("""
<style>
/* Upload box perusa */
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
/* Upload button perusa */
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
/* Sidebar upload-um perusa */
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
st.caption("Meeting → AI Drafts → PM Approval → Jira Sync | Banking Domain")

if "drafts" not in st.session_state: st.session_state.drafts = None
if "approved" not in st.session_state: st.session_state.approved = []
if "transcript_text" not in st.session_state: st.session_state.transcript_text = ""
if "uploader_key" not in st.session_state: st.session_state.uploader_key = 0

def get_api_key():
    try:
        if hasattr(st, "secrets") and "GEMINI_API_KEY" in st.secrets:
            return st.secrets["GEMINI_API_KEY"]
    except Exception:
        pass
    return os.getenv("GEMINI_API_KEY")

# ================= SIDEBAR =================
st.sidebar.header("1. Meeting Source")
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
        help="TXT or Zoom Video / Audio upload pannalam - 200MB per file"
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
    if not transcript:
        st.error("Transcript illaye! Sample select pannu / Upload pannu")
    elif not get_api_key():
        st.error("GEMINI_API_KEY Secrets-la illaye! Streamlit -> Manage app -> Settings -> Secrets-la add pannu")
    else:
        try:
            with st.spinner("AI reading meeting..."):
                st.session_state.drafts = analyze_meeting(transcript, get_api_key())
                st.success("Drafts Ready!")
        except Exception as e:
            st.error(f"AI Error: {e}")

# ================= REVIEW QUEUE =================
if st.session_state.drafts:
    d = st.session_state.drafts
    st.header("📋 Review Queue - PM Approval Required")
    st.warning("⚠️ Nothing goes to Jira without your approval!")

    st.subheader("Minutes")
    st.text_area("Edit Minutes", d.get("minutes", ""), height=80)

    st.subheader("Action Items - Approve to Sync to Jira")
    approved_tasks = [a.get('task', '') for a in st.session_state.approved]

    for i, item in enumerate(d.get("action_items", [])):
        task_name = item.get('task', '')
        c1, c2, c3 = st.columns([3, 1, 1])
        c1.write(f"**{task_name}** - {item.get('owner', '')} - Due {item.get('due_date', '')}")
        c2.write(item.get('priority', ''))
        if task_name in approved_tasks:
            c3.success("✅ Approved")
        elif c3.button("✅ Approve", key=f"a{i}"):
            try:
                result = create_jira_issue(task_name)
                if isinstance(result, dict) and result.get("duplicate"):
                    st.warning(f"Duplicate blocked! Already in Jira as {result.get('key')}: {task_name}")
                    st.session_state.approved.append(item)
                    st.rerun()
                else:
                    st.session_state.approved.append(item)
                    st.success(f"Synced to Jira: {task_name}")
                    st.rerun()
            except Exception as e:
                st.error(f"Jira Sync failed: {e}")
                st.info("Demo mode: Approved locally")
                st.session_state.approved.append(item)
                st.rerun()

    st.subheader("Risks / Issues")
    for r in d.get("risks", []):
        st.error(f"**{r.get('risk', '')}** | Impact: {r.get('impact', '')} | Fix: {r.get('mitigation', '')}")

    st.subheader("Scope Changes")
    for s in d.get("scope_changes", []):
        st.info(f"**{s.get('change', '')}** | Impact: {s.get('impact', '')}")

    st.subheader("Decisions")
    for dec in d.get("decisions", []):
        st.write(f"• {dec}")

    st.subheader("Live Jira Issues - SCRUM Project")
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
                    st.write(f"• {key}: {summary} - {status_name}")
                    found = True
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
