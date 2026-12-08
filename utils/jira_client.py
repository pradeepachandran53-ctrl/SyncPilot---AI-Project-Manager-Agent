import os
import requests
from requests.auth import HTTPBasicAuth

def _get_config():
    # Streamlit Secrets + .env rendu support
    try:
        import streamlit as st
        if "JIRA_URL" in st.secrets:
            return {
                "url": st.secrets["JIRA_URL"],
                "email": st.secrets["JIRA_EMAIL"],
                "token": st.secrets["JIRA_API_TOKEN"],
                "project": st.secrets.get("JIRA_PROJECT", "SCRUM")
            }
    except Exception:
        pass
    return {
        "url": os.getenv("JIRA_URL"),
        "email": os.getenv("JIRA_EMAIL"),
        "token": os.getenv("JIRA_API_TOKEN"),
        "project": os.getenv("JIRA_PROJECT", "SCRUM")
    }

def get_jira_issues():
    cfg = _get_config()
    if not cfg["url"] or not cfg["token"]:
        return []
    url = f"{cfg['url']}/rest/api/3/search?jql=project={cfg['project']}"
    try:
        r = requests.get(url, auth=HTTPBasicAuth(cfg["email"], cfg["token"]), headers={"Accept": "application/json"}, timeout=10)
        if r.status_code == 200:
            return r.json().get("issues", [])
    except Exception as e:
        print(f"Jira fetch error: {e}")
    return []

def is_duplicate(task_name):
    """Already Jira-la iruka nu check pannu"""
    issues = get_jira_issues()
    task_clean = task_name.strip().lower()
    for iss in issues:
        summary = iss.get("fields", {}).get("summary", "").strip().lower()
        if summary == task_clean:
            return iss.get("key", "Exists")
    return None

def create_jira_issue(task_name):
    # DUPLICATE AUTOMATION - Irundha thirumba create pannaadhu
    existing_key = is_duplicate(task_name)
    if existing_key:
        print(f"Duplicate blocked: {task_name} already exists as {existing_key}")
        return {"duplicate": True, "key": existing_key}

    cfg = _get_config()
    if not cfg["url"] or not cfg["token"]:
        raise Exception("Jira not configured")

    url = f"{cfg['url']}/rest/api/3/issue"
    payload = {
        "fields": {
            "project": {"key": cfg["project"]},
            "summary": task_name,
            "issuetype": {"name": "Task"},
            "description": {
                "type": "doc", "version": 1,
                "content": [{"type": "paragraph", "content": [{"type": "text", "text": f"Created by SyncPilot AI from meeting. Task: {task_name}"}]}]
            }
        }
    }
    r = requests.post(url, json=payload, auth=HTTPBasicAuth(cfg["email"], cfg["token"]), headers={"Accept": "application/json", "Content-Type": "application/json"}, timeout=10)
    if r.status_code in [200, 201]:
        return r.json()
    raise Exception(f"Jira create failed: {r.status_code} {r.text[:200]}")
