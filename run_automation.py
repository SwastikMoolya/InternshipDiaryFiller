"""
run_automation.py — Standalone script launched as a subprocess by automation.py.
Reuses a saved browser session (session.json) — no login required.

First time setup:
    python save_session.py   ← run once, log in manually, session saved
After that:
    app.py calls this automatically via automation.py
"""

import sys
import json
import os
import datetime
from playwright.sync_api import sync_playwright
from dotenv import load_dotenv

load_dotenv()

PORTAL_URL   = "https://vtu.internyet.in/dashboard/student/diary-entries"
SESSION_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "session.json")


def _navigate_to_month(page, target_date) -> None:
    """Navigate calendar prev/next until the target month/year is showing."""
    import datetime
    for _ in range(24):
        # Target only the selects INSIDE the calendar popover (not the internship dropdown)
        # The calendar selects are inside the popover content div
        calendar = page.locator("[data-radix-popper-content-wrapper], [role='dialog'], .rdp, [data-slot='calendar']").last
        selects = calendar.locator("select")

        # Fallback: find selects that have month names as options
        all_selects = page.locator("select").all()
        month_sel = None
        year_sel  = None
        for sel in all_selects:
            first_opt = sel.evaluate("el => el.options[0]?.text || ''")
            if first_opt in ("Jan", "Feb", "Mar", "Apr", "May", "Jun",
                             "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"):
                month_sel = sel
            try:
                val = int(sel.evaluate("el => el.options[0]?.value || ''"))
                if 2000 <= val <= 2100:
                    year_sel = sel
            except Exception:
                pass

        if not month_sel or not year_sel:
            # Can't find selects — just use arrows to navigate
            pass
        else:
            cur_month_text = month_sel.evaluate("el => el.options[el.selectedIndex].text")
            cur_year       = int(year_sel.evaluate("el => el.options[el.selectedIndex].value"))
            cur_month_num  = datetime.datetime.strptime(cur_month_text.strip(), "%b").month

            if cur_month_num == target_date.month and cur_year == target_date.year:
                return  # already on correct month

            if (cur_year, cur_month_num) < (target_date.year, target_date.month):
                page.locator("button[aria-label='Go to the Next Month']").click()
            else:
                page.locator("button[aria-label='Go to the Previous Month']").click()
            page.wait_for_timeout(400)
            continue

        # Fallback: check if target day button is already visible
        data_day = f"{target_date.month}/{target_date.day}/{target_date.year}"
        if page.locator(f"button[data-day='{data_day}']").count() > 0:
            return
        # Navigate by arrow
        page.locator("button[aria-label='Go to the Next Month']").click()
        page.wait_for_timeout(400)


def _day_with_suffix(day: int) -> str:
    """Convert day integer to ordinal string: 1 -> '1st', 22 -> '22nd' etc."""
    if 11 <= day <= 13:
        return f"{day}th"
    return {1: f"{day}st", 2: f"{day}nd", 3: f"{day}rd"}.get(day % 10, f"{day}th")


def main():
    args_file = sys.argv[1]
    with open(args_file, "r") as f:
        args = json.load(f)

    summary       = args["summary"]
    learnings     = args["learnings"]
    selected_date = datetime.date.fromisoformat(args["selected_date"])
    skills        = args["skills"]
    hours         = args["hours"]
    test_mode     = args["test_mode"]

    if not os.path.exists(SESSION_FILE):
        print(json.dumps({
            "success": False,
            "error": "session.json not found. Run `python save_session.py` first to save your login session."
        }))
        sys.exit(1)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False, slow_mo=300)

        # ── Load saved session — skips login entirely ─────────────────────────
        context = browser.new_context(storage_state=SESSION_FILE)
        page    = context.new_page()

        # ── 1. Go straight to diary entries page ──────────────────────────────
        page.goto(PORTAL_URL, wait_until="domcontentloaded")

        # ── If session expired, detect redirect to login ───────────────────────
        if "/login" in page.url or "/signin" in page.url:
            print(json.dumps({
                "success": False,
                "error": "Session expired. Run `python save_session.py` again to refresh your login."
            }))
            browser.close()
            sys.exit(1)

        page.wait_for_load_state("networkidle")

        # ── 2. Click Create ───────────────────────────────────────────────────
        page.locator("a[data-slot='button'][href*='student-diary']").click()

        # ── 3. Select internship (only one option) ────────────────────────────
        page.click("text=Choose internship")
        page.locator("div[role='option']").first.click()

        # # ── 4. Select date via calendar ───────────────────────────────────────
        # day   = selected_date.day
        # month = selected_date.strftime("%b")
        # year  = selected_date.year

        # "Pick a Date" is itself the popover trigger button
        page.locator("button[data-slot='popover-trigger']").click()
        page.wait_for_timeout(800)

        # Wait for any day button to appear (confirms calendar is open)
        page.wait_for_selector("button[data-day]", timeout=8000)
        page.wait_for_timeout(400)

        # Navigate to correct month/year using prev/next arrows if needed
        _navigate_to_month(page, selected_date)

        # Click day using confirmed data-day format: M/D/YYYY (no leading zeros)
        data_day = f"{selected_date.month}/{selected_date.day}/{selected_date.year}"
        page.locator(f"button[data-day='{data_day}']").click()
        page.wait_for_timeout(300)

        # ── 5. Continue ───────────────────────────────────────────────────────
        page.locator("button[type='submit']").click()
        page.wait_for_load_state("networkidle")

        # ── 6. Fill form ──────────────────────────────────────────────────────
        page.wait_for_selector("text=Work Summary")

        page.fill("textarea", summary)
        page.fill("input[type='number']", str(hours))
        page.get_by_placeholder("What did you learn or ship today?").fill(learnings)

        # React Select component — must type into the hidden input by id
        for skill in skills:
            # Click the react-select input directly
            skill_input = page.locator("input#react-select-2-input")
            skill_input.click()
            skill_input.type(skill, delay=80)
            page.wait_for_timeout(400)

            # Wait for dropdown option to appear and click it
            # React Select shows matching options in a menu
            option = page.locator(".react-select__option").filter(has_text=skill).first
            try:
                option.wait_for(timeout=3000)
                option.click()
            except Exception:
                # If no dropdown option, try pressing Enter to create tag
                page.keyboard.press("Enter")
            page.wait_for_timeout(300)

        # ── 7. Save or pause ──────────────────────────────────────────────────
        if test_mode:
            page.pause()
        else:
            page.get_by_role("button", name="Save").click()
            page.wait_for_timeout(2000)

        page.wait_for_timeout(1000)
        browser.close()

    print(json.dumps({"success": True}))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        import traceback
        print(json.dumps({
            "success":   False,
            "error":     str(e),
            "traceback": traceback.format_exc()
        }))
        sys.exit(1)
