from google import genai
import json
import time

def analyze_meeting(transcript, api_key):
    client = genai.Client(api_key=api_key)
    prompt = f"""
    You are an AI Project Manager. Analyze transcript and return ONLY valid JSON:
    {{
      "minutes": "summary in 4 lines",
      "action_items": [{{"task": "", "owner": "", "due_date": "YYYY-MM-DD", "priority": "High/Medium/Low", "jira_summary": "", "evidence": "exact transcript line for this task"}}],
      "risks": [{{"risk": "", "impact": "", "mitigation": ""}}],
      "scope_changes": [{{"change": "", "impact": ""}}],
      "decisions": ["..."]
    }}
    Rules - Very Important:
    1. You are helping a Project Manager. Never write directly to Jira. You only create drafts for Project Manager approval.
    2. If owner is not mentioned in transcript, leave owner as empty "". DO NOT guess. Project Manager will assign it.
    3. If due_date is not mentioned, leave due_date as empty "". DO NOT guess a date.
    4. For every action item, you MUST include evidence - the exact line from the transcript where this task was said.
    5. If a task is a duplicate of an existing task, still list it once. Do not create duplicates.

    Transcript: {transcript}
    """
    # Dec 2026 pudhu models - Google maathitanga
    models = ["gemini-3.5-flash-lite", "gemini-3-flash", "gemini-3.5-flash", "gemini-2.5-flash"]
    last_error = None
    for model in models:
        try:
            res = client.models.generate_content(model=model, contents=prompt)
            clean = res.text.replace("```json","").replace("```","").strip()
            return json.loads(clean)
        except Exception as e:
            last_error = e
            print(f"Model {model} failed, trying next... Error: {e}")
            time.sleep(2)
            continue

    raise Exception(f"All models busy. 1 min wait pannitu try pannu. Last error: {last_error}")
