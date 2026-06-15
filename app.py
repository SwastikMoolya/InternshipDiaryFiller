import streamlit as st
import datetime
import json
import pathlib
from llm import generate_diary_content
from automation import run_automation

st.set_page_config(page_title="Internship Diary Bot", page_icon="📓", layout="centered")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Mono:wght@400;700&family=DM+Sans:wght@300;400;500;600&display=swap');
html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; background-color: #0f0f0f; color: #e8e8e8; }
.stApp { background-color: #0f0f0f; }
h1, h2, h3 { font-family: 'Space Mono', monospace !important; letter-spacing: -0.02em; }
.header-block { background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%); border: 1px solid #e94560; border-radius: 12px; padding: 2rem 2.5rem; margin-bottom: 2rem; }
.header-block h1 { font-size: 2rem; color: #fff; margin: 0 0 0.3rem 0; }
.header-block p  { color: #a0aec0; margin: 0; font-size: 0.95rem; }
.section-label { font-family: 'Space Mono', monospace; font-size: 0.7rem; letter-spacing: 0.15em; text-transform: uppercase; color: #e94560; margin-bottom: 0.4rem; }
.step-badge { display: inline-flex; align-items: center; gap: 0.5rem; font-family: 'Space Mono', monospace; font-size: 0.72rem; letter-spacing: 0.1em; text-transform: uppercase; background: #1a1a2e; border: 1px solid #e9456060; color: #e94560; border-radius: 999px; padding: 0.25rem 0.85rem; margin-bottom: 1rem; }
.output-card-title { font-family: 'Space Mono', monospace; font-size: 0.65rem; letter-spacing: 0.2em; text-transform: uppercase; color: #e94560; margin-bottom: 0.4rem; margin-top: 1rem; }
.status-pill { display: inline-block; padding: 0.3rem 0.9rem; border-radius: 999px; font-size: 0.78rem; font-family: 'Space Mono', monospace; font-weight: 700; letter-spacing: 0.05em; margin-bottom: 1rem; }
.pill-test { background: #2d1f00; color: #f59e0b; border: 1px solid #f59e0b40; }
.pill-live { background: #0f2d1f; color: #34d399; border: 1px solid #34d39940; }
.stTextArea textarea { background: #1a1a1a !important; border: 1px solid #2d2d2d !important; border-radius: 8px !important; color: #e8e8e8 !important; font-family: 'DM Sans', sans-serif !important; font-size: 0.93rem !important; }
.stTextArea textarea:focus { border-color: #e94560 !important; box-shadow: 0 0 0 2px #e9456020 !important; }
div[data-testid="stDateInput"] input { background: #1a1a1a !important; border: 1px solid #2d2d2d !important; color: #e8e8e8 !important; border-radius: 8px !important; }
.stButton > button { font-family: 'Space Mono', monospace !important; font-size: 0.8rem !important; letter-spacing: 0.08em !important; border-radius: 8px !important; transition: all 0.2s ease !important; }
.stCheckbox label { color: #a0aec0 !important; font-size: 0.9rem !important; }
div[data-testid="stExpander"] { background: #161616 !important; border: 1px solid #2d2d2d !important; border-radius: 8px !important; }
hr { border-color: #2d2d2d !important; }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="header-block">
  <h1>📓 Internship Diary Bot</h1>
  <p>Drop your raw notes → get polished diary content → auto-submit to the portal</p>
</div>
""", unsafe_allow_html=True)

with st.sidebar:
    st.markdown('<div class="section-label">⚙ Configuration</div>', unsafe_allow_html=True)
    test_mode = st.checkbox("🛡 Test Mode (no submit)", value=True)
    if test_mode:
        st.markdown('<span class="status-pill pill-test">● TEST MODE</span>', unsafe_allow_html=True)
        st.caption("Form will fill but **not** submit. Browser pauses for review.")
    else:
        st.markdown('<span class="status-pill pill-live">● LIVE MODE</span>', unsafe_allow_html=True)
        st.caption("Form will be fully submitted to the portal.")
    st.divider()
    st.markdown('<div class="section-label">🔧 Skills to Tag</div>', unsafe_allow_html=True)
    skills_input = st.text_input("Comma-separated", value="Python, Machine Learning")
    skills_list  = [s.strip() for s in skills_input.split(",") if s.strip()]
    st.caption(f"Will tag: {', '.join(skills_list)}")
    st.divider()
    st.markdown('<div class="section-label">⏱ Hours Worked</div>', unsafe_allow_html=True)
    hours_worked = st.number_input("Hours", min_value=1, max_value=12, value=9, step=1)

# ── Disk cache ──────────────────────────────────────────────────────────────────
CACHE_FILE = pathlib.Path(__file__).parent / ".diary_cache.json"

def _load_cache():
    try:
        data = json.loads(CACHE_FILE.read_text())
        return data.get("summary", ""), data.get("learnings", "")
    except Exception:
        return "", ""

def _save_cache(summary, learnings):
    try:
        CACHE_FILE.write_text(json.dumps({"summary": summary, "learnings": learnings}))
    except Exception:
        pass

# ── Session state — only initialise once on first load ─────────────────────────
if "summary" not in st.session_state:
    s, l = _load_cache()
    st.session_state.summary   = s
    st.session_state.learnings = l
    st.session_state.generated = bool(s)
    st.session_state.gen_version = 0   # incremented on each new generation

# ══════════════════════════════════════════════════════════════════════════════
# STEP 1
# ══════════════════════════════════════════════════════════════════════════════
st.markdown('<div class="step-badge">● Step 1 — Your Notes</div>', unsafe_allow_html=True)

col1, col2 = st.columns([3, 1])
with col1:
    st.markdown('<div class="section-label">📝 Daily Work Notes</div>', unsafe_allow_html=True)
    user_notes = st.text_area(
        label="", height=160, key="user_notes",
        placeholder="- Fixed the data pipeline bug\n- Attended standup\n- Started ML model evaluation\n- Reviewed PR from teammate",
    )
with col2:
    st.markdown('<div class="section-label">📅 Date</div>', unsafe_allow_html=True)
    selected_date = st.date_input(label="", value=datetime.date.today(), key="selected_date")

st.markdown("---")

if st.button("✨  Generate Content", use_container_width=True, type="primary"):
    if not user_notes.strip():
        st.warning("Please enter your daily work notes first.")
    else:
        with st.spinner("Generating diary content…"):
            result = generate_diary_content(user_notes, selected_date)

        if result["success"]:
            st.session_state.summary     = result["summary"]
            st.session_state.learnings   = result["learnings"]
            st.session_state.generated   = True
            st.session_state.gen_version += 1   # force new widget keys below
            _save_cache(result["summary"], result["learnings"])
            st.success("✅ Content generated!")
        else:
            st.error(f"LLM error: {result['error']}")

# ══════════════════════════════════════════════════════════════════════════════
# STEP 2 — shown only after generation
# ══════════════════════════════════════════════════════════════════════════════
if st.session_state.get("generated") and st.session_state.summary:
    st.markdown("---")
    st.markdown('<div class="step-badge">● Step 2 — Review &amp; Edit</div>', unsafe_allow_html=True)

    v = st.session_state.gen_version   # changes every generation → fresh widget

    st.markdown(
        '<div class="output-card-title">✏️ Work Summary '
        '<span style="color:#555;font-size:0.6rem">EDITABLE</span></div>',
        unsafe_allow_html=True
    )
    edited_summary = st.text_area(
        label="", label_visibility="collapsed",
        value=st.session_state.summary,
        height=220,
        key=f"edit_summary_{v}",
        help="Edit before submitting"
    )

    st.markdown(
        '<div class="output-card-title">✏️ Learnings / Outcomes '
        '<span style="color:#555;font-size:0.6rem">EDITABLE</span></div>',
        unsafe_allow_html=True
    )
    edited_learnings = st.text_area(
        label="", label_visibility="collapsed",
        value=st.session_state.learnings,
        height=130,
        key=f"edit_learnings_{v}",
        help="Edit before submitting"
    )

    # Auto-save any manual edits to disk
    if edited_summary != st.session_state.summary or edited_learnings != st.session_state.learnings:
        _save_cache(edited_summary, edited_learnings)

    # ══════════════════════════════════════════════════════════════════════════
    # STEP 3
    # ══════════════════════════════════════════════════════════════════════════
    st.markdown("---")
    st.markdown('<div class="step-badge">● Step 3 — Automate</div>', unsafe_allow_html=True)

    if st.button(
        "🚀  Submit to Portal" if not test_mode else "🧪  Test on Portal",
        use_container_width=True, type="primary",
    ):
        with st.spinner("Launching browser automation…"):
            automation_result = run_automation(
                summary=edited_summary,
                learnings=edited_learnings,
                selected_date=selected_date,
                skills=skills_list,
                hours=hours_worked,
                test_mode=test_mode,
            )
        if automation_result["success"]:
            if test_mode:
                st.info("✅ Form filled. Browser paused — verify then close.")
            else:
                st.success("🎉 Diary entry submitted successfully!")
        else:
            st.error(f"Automation failed: {automation_result['error']}")
            with st.expander("Error details"):
                st.code(automation_result.get("traceback", ""))
