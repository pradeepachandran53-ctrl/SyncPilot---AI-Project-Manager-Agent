import requests, os
from requests.auth import HTTPBasicAuth

def get_jira_issues():
    url = f"{os.getenv('JIRA_URL')}/rest/api/3/search/jql?jql=project=SCRUM"
    auth = HTTPBasicAuth(os.getenv('JIRA_EMAIL'), os.getenv('JIRA_API_TOKEN'))
    r = requests.get(url, auth=auth, headers={"Accept": "application/json"})
    if r.status_code == 200:
        return r.json().get('issues', [])
    print(f"Jira Get Failed: {r.status_code} {r.text}")
    return []

def create_jira_issue(summary, assignee_name=""):
    url = f"{os.getenv('JIRA_URL')}/rest/api/3/issue"
    auth = HTTPBasicAuth(os.getenv('JIRA_EMAIL'), os.getenv('JIRA_API_TOKEN'))
    payload = {
        "fields": {
            "project": {"key": "SCRUM"},
            "summary": summary,
            "issuetype": {"name": "Task"}
        }
    }
    r = requests.post(url, json=payload, auth=auth, headers={"Content-Type": "application/json"})
    # Error-na app-ku theriyanum - hide panna koodadhu
    if r.status_code not in [200, 201]:
        raise Exception(f"Jira Error {r.status_code}: {r.text[:300]}")
    return r.json()
