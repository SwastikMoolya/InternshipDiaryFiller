"""
llm.py — OpenRouter-powered diary content generator (GPT-4o)
"""

import os
import re
import requests
from dotenv import load_dotenv

load_dotenv()

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
MODEL              = "openai/gpt-4o"
API_URL            = "https://openrouter.ai/api/v1/chat/completions"

SYSTEM_PROMPT = """You are helping a 4th year Computer Science student write internship diary entries.

Tone rules:
- Write in simple, clear, professional English
- Sound like a focused CS student — calm, factual, slightly personal
- NEVER use casual/slang words like: chill, relax, vibe, cool, awesome, super, hey, basically, kinda, gonna, wanna, stuff, things, lots
- Do NOT use corporate buzzwords either: synergy, leverage, utilize, streamline, cutting-edge
- Use technical terms naturally and correctly
- No filler phrases like "In conclusion", "Overall it was a great day", "It was an interesting experience"
- Write in past tense, first person ("I worked on...", "I fixed...", "I learned...")
- Keep sentences short and direct

Output format (STRICTLY follow this, no extra text before or after):
Work Summary:
<exactly 7-8 lines describing the day's work>

Learnings:
<exactly 2-3 lines of what was technically learned>"""


def generate_diary_content(notes: str, date) -> dict:
    """
    Generate diary content from raw user notes via OpenRouter (GPT-4o).

    Returns:
        dict with keys: success (bool), summary (str), learnings (str), error (str)
    """
    if not OPENROUTER_API_KEY:
        return {
            "success": False, "summary": "", "learnings": "", "raw": "",
            "error": "OPENROUTER_API_KEY not found in .env",
        }

    user_message = f"""Date: {date.strftime('%d %B %Y')}

My work today (raw notes):
{notes}

Generate the diary entry now."""

    try:
        response = requests.post(
            API_URL,
            headers={
                "Authorization": f"Bearer {OPENROUTER_API_KEY}",
                "Content-Type": "application/json",
                "HTTP-Referer": "https://github.com/internship-diary-bot",
            },
            json={
                "model": MODEL,
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user",   "content": user_message},
                ],
                "temperature": 0.7,
                "max_tokens": 600,
            },
            timeout=30,
        )

        response.raise_for_status()
        data     = response.json()
        raw_text = data["choices"][0]["message"]["content"].strip()
        parsed   = _parse_output(raw_text)

        return {
            "success":   True,
            "summary":   parsed["summary"],
            "learnings": parsed["learnings"],
            "raw":       raw_text,
            "error":     None,
        }

    except requests.exceptions.HTTPError as e:
        return {"success": False, "summary": "", "learnings": "", "raw": "",
                "error": f"HTTP {response.status_code}: {response.text}"}
    except Exception as e:
        return {"success": False, "summary": "", "learnings": "", "raw": "",
                "error": str(e)}


def _parse_output(text: str) -> dict:
    """Parse LLM output into summary and learnings sections."""
    pattern = re.split(r"(?i)learnings\s*[:/]?\s*\n", text, maxsplit=1)

    if len(pattern) == 2:
        summary_part = re.sub(r"(?i)^work\s+summary\s*[:/]?\s*\n?", "", pattern[0], flags=re.MULTILINE)
        return {"summary": summary_part.strip(), "learnings": pattern[1].strip()}

    # Fallback
    summary = re.sub(r"(?i)^work\s+summary\s*[:/]?\s*\n?", "", text, flags=re.MULTILINE).strip()
    return {"summary": summary, "learnings": ""}
