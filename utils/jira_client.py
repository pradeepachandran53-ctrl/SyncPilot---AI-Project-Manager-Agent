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

def get_active_sprint_id():
    """Board-la irukura Active / Sprint 0-a kandupidu"""
    cfg = _get_config()
    try:
        r = requests.get(
            f"{cfg['url']}/rest/agile/1.0/board?projectKeyOrId={cfg['project']}",
            auth=HTTPBasicAuth(cfg["email"], cfg["token"]),
            headers={"Accept": "application/json"}, timeout=10
        )
        if r.status_code != 200:
            print(f"Board fetch failed: {r.status_code}")
            return None
        boards = r.json().get("values", [])
        if not boards:
            return None
        board_id = boards[0]["id"]

        r2 = requests.get(
            f"{cfg['url']}/rest/agile/1.0/board/{board_id}/sprint?state=active,future",
            auth=HTTPBasicAuth(cfg["email"], cfg["token"]),
            headers={"Accept": "application/json"}, timeout=10
        )
        if r2.status_code != 200:
            print(f"Sprint fetch failed: {r2.status_code}")
            return None
        sprints = r2.json().get("values", [])
        if not sprints:
            return None
        # First sprint = Sprint 0 / Active sprint
        return sprints[0]["id"]
    except Exception as e:
        print(f"Sprint fetch error: {e}")
        return None

def move_to_sprint(issue_key, sprint_id):
    """Ticket-a Sprint-ku move pannu"""
    if not sprint_id or not issue_key:
        return
    cfg = _get_config()
    try:
        r = requests.post(
            f"{cfg['url']}/rest/agile/1.0/sprint/{sprint_id}/issue",
            json={"issues": [issue_key]},
            auth=HTTPBasicAuth(cfg["email"], cfg["token"]),
            headers={"Accept": "application/json", "Content-Type": "application/json"}, timeout=10
        )
        print(f"Move {issue_key} to sprint {sprint_id}: {r.status_code}")
    except Exception as e:
        print(f"Move to sprint failed: {e}")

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
        new_key = r.json().get("key")
        # AUTO SPRINT AUTOMATION - Create aana udane Sprint 0-ku poayidum
        sprint_id = get_active_sprint_id()
        move_to_sprint(new_key, sprint_id)
        print(f"Auto moved {new_key} to Sprint {sprint_id}")
        return r.json()
    raise Exception(f"Jira create failed: {r.status_code} {r.text[:200]}")
