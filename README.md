# 📓 Internship Diary Bot

AI-powered workflow automation that turns your raw daily notes into polished
diary entries and submits them to your internship portal — automatically.

```
Raw notes  →  Groq LLM  →  Polished content  →  Playwright  →  Portal
```

---

## 🗂 Project Structure

```
internship_diary_bot/
├── app.py            # Streamlit UI
├── llm.py            # Groq content generation
├── automation.py     # Playwright browser automation
├── requirements.txt
├── .env.example      # Copy → .env and fill in your values
└── README.md
```

---

## ⚡ Quick Start

### 1. Install dependencies

```bash
pip install -r requirements.txt
playwright install chromium
```

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env with your portal credentials + Groq API key
```

### 3. Update selectors

Open `automation.py` and update two things:

**a) Portal URL** (line ~20):
```python
PORTAL_URL = "https://your-actual-portal.com"
```

**b) SELECTORS dict** (lines ~22–42):
Map each key to the real CSS selectors from your portal.
Use browser DevTools (F12 → inspect element) to find them.

### 4. Run the app

```bash
streamlit run app.py
```

---

## 🧪 Test Mode (recommended first run)

Test Mode is ON by default in the sidebar.

- Fills the entire form
- **Does NOT click Save**
- Opens a browser DevTools pause so you can verify before submitting

Once satisfied, uncheck "Test Mode" in the sidebar and click Submit.

---

## 🔧 Selector Guide

Open your portal in Chrome, press F12, and inspect each element:

| Field             | What to look for                            |
|-------------------|---------------------------------------------|
| Email input       | `input[type="email"]` or `name="email"`     |
| Password input    | `input[type="password"]`                    |
| Create button     | Button text "Create" — right-click → Copy selector |
| Internship dropdown | `<select>` element near "Internship"      |
| Calendar trigger  | Input or button that opens the date picker  |
| Day cells         | `<td>` or `<button>` inside calendar grid  |
| Summary textarea  | `<textarea>` near "Work Summary" label      |
| Hours input       | `<input type="number">` near "Hours"        |
| Learnings textarea| `<textarea>` near "Learnings/Outcomes"      |
| Skills input      | `<input>` inside a tag/chip component       |
| Save button       | Button text "Save" at bottom of form        |

---

## 🔐 Security Notes

- Your `.env` file is gitignored — never commit it
- Credentials are loaded at runtime via `python-dotenv`
- The bot runs headed (visible browser) so you can monitor it

---

## 🛠 Troubleshooting

| Problem | Fix |
|---------|-----|
| Calendar click fails | Add `page.pause()` before `_pick_date()` and inspect the DOM live |
| Skills not tagging | Some tag inputs need `page.press("Enter")` vs `Keyboard.press` — try both |
| Login redirect loop | Portal may use session cookies — try adding `context.storage_state()` |
| Selector not found | Use Playwright's codegen: `playwright codegen <your-portal-url>` |

### Playwright codegen (easiest way to find selectors)

```bash
playwright codegen https://your-portal-url.com
```

This opens a browser + records every click/type as Playwright code —
copy the selectors directly into `automation.py`.
