from google import genai
import json
import time

def analyze_meeting(transcript, api_key):
    client = genai.Client(api_key=api_key)
    prompt = f"""
    You are an AI Project Manager. Analyze transcript and return ONLY valid JSON:
    {{
      "minutes": "summary in 4 lines",
      "action_items": [{{"task": "", "owner": "", "due_date": "YYYY-MM-DD", "priority": "High/Medium/Low", "jira_summary": ""}}],
      "risks": [{{"risk": "", "impact": "", "mitigation": ""}}],
      "scope_changes": [{{"change": "", "impact": ""}}],
      "decisions": ["..."]
    }}
    Transcript: {transcript}
    """
    # Try models one by one - busy-na next model
    #models = ["gemini-3.8-flash", "gemini-2.5-flash", "gemini-2.0-flash-lite", "gemini-1.5-flash"]

    models = ["gemini-3.8-flash", "gemini-3.5-flash-lite", "gemini-3-flash", "gemini-3-pro"]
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
