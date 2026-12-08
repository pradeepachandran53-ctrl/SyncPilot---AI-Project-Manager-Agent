import requests, os
def get_github_activity(repo):
    # repo = "owner/repo" e.g. "pradeep/point-one-zero"
    token = os.getenv('GITHUB_TOKEN')
    headers = {"Authorization": f"token {token}"} if token else {}
    url = f"https://api.github.com/repos/{repo}/commits?per_page=5"
    r = requests.get(url, headers=headers)
    if r.status_code == 200:
        return [(c['commit']['message'], c['commit']['author']['name']) for c in r.json()]
    return [("Demo: fix payment webhook", "Priya"), ("Demo: add UPI refund UI", "Pradeep")]
