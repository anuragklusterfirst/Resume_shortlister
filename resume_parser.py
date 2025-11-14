

import os
import json
import re
from dotenv import load_dotenv
from groq import Groq


# Optionally load dotenv here if this module runs standalone
# If loading in app.py early, this can be omitted here
# load_dotenv()


def get_groq_client():
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError("GROQ_API_KEY environment variable not set")
    return Groq(api_key=api_key)


def score_resume_with_jd(resume_text, jd_text):
    client = get_groq_client()
    prompt = f"""
You are an expert HR recruiter and ATS system.
You MUST return only a valid JSON object with the following schema:

{{
  "score": int (0-100),
  "name": string,
  "experience": string,
  "key_skills": [string],
  "relevant_projects": [string],
  "education": string,
  "reason_for_selection": [string],
  "file_name": string  # optional - if present include the resume file name
}}

Scoring Criteria:
- Match of technical skills, tools, and technologies.
- Years of experience and relevance to JD.
- Relevant projects matching the role.
- Educational qualifications required by JD.
- Certifications or achievements that add value.

Important Instructions:
- "reason_for_selection" must ONLY include JD-relevant factors (skills, tools, projects, education, certifications, achievements).
- NEVER include traits like "hard-working", "team player", "good communication skills".
- Return MAX 3 concise reasons smaller in sentence(4-10 words).

- If no strong professional reason is found, return "Not Found".
- Do NOT include explanations outside JSON.
- Always ensure JSON keys match the schema exactly.
- If information is missing in resume, fill the value as "Not Found".
- NO extra text outside JSON.

Now, evaluate the following:

JD: {jd_text}
Resume: {resume_text}
"""
    response = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.0,
        max_tokens=512
    )
    # return response.choices[0].message.content
    raw = response.choices[0].message.content

    # Force valid JSON
    match = re.search(r'({[\s\S]*})', raw)
    if not match:
        return json.dumps({
            "score": 0,
            "name": "N/A",
            "experience": "Not Found",
            "key_skills": [],
            "relevant_projects": [],
            "education": "Not Found",
            "reason_for_selection": ["Not Found"],
            "file_name": "N/A"
        })
    json_block = match.group(1)
    json_block = json_block.replace("'", '"')
    json_block = re.sub(r',\s*([}\]])', r'\1', json_block)
    return json_block


def score_resumes_batch(resume_batch, jd_text):
    client = get_groq_client()
    chunk_entries = []
    for i, r in enumerate(resume_batch, 1):
        fname = r.get("file_name", f"resume_{i}")
        text = r.get("text", "")[:2000]
        chunk_entries.append(f"### RESUME_{i} | file_name: {fname}\n{text}")

    combined_resumes_text = "\n\n".join(chunk_entries)

    prompt = f"""
You are an expert HR recruiter and ATS system.
You MUST return only a valid JSON ARRAY (list) where each element is a JSON object with the following schema:

{{
  "file_name": string,
  "score": int (0-100),
  "name": string,
  "experience": string,
  "key_skills": [string],
  "relevant_projects": [string],
  "education": string,
  "reason_for_selection": [string]
}}

Important:
- The returned array must have ONE element per resume in the exact order they appear in the prompt.
- Each object's "file_name" must match the file name provided in the prompt.
- "reason_for_selection" must ONLY include JD-relevant professional factors.
- NEVER include generic traits like "hard-working", "team player" etc.
- If information is missing, set fields to "Not Found".
- Do NOT include any text outside the JSON.

JD:
{jd_text}

RESUMES:
{combined_resumes_text}
"""

    response = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.0,
        max_tokens=1000
    )

    model_text = response.choices[0].message.content

    match = re.search(r'(\[[\s\S]*\])', model_text)
    if not match:
        raise ValueError("No JSON array found in batch model output")
    json_block = match.group(1)
 
    json_block = json_block.replace("'", '"')
    json_block = re.sub(r',\s*([}\]])', r'\1', json_block)

    parsed = json.loads(json_block)

    for i, item in enumerate(parsed):
        if "file_name" not in item:
            item["file_name"] = resume_batch[i].get("file_name", f"resume_{i+1}")
    return parsed
