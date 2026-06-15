"""
save_session.py — Run this ONCE to save your browser session.

It opens a real browser window, you log in manually,
then press Enter in the terminal — session is saved to session.json.

After this, run_automation.py will reuse the saved session
and never ask you to log in again.
"""

import os
import asyncio
from playwright.sync_api import sync_playwright

SESSION_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "session.json")


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context()
        page    = context.new_page()

        page.goto("https://vtu.internyet.in/")
        print("\n✅ Browser opened.")
        print("👉 Log in manually in the browser window.")
        print("   Once you're on the dashboard, come back here and press Enter.\n")
        input("Press Enter after you've logged in...")

        context.storage_state(path=SESSION_FILE)
        print(f"\n✅ Session saved to: {SESSION_FILE}")
        print("   You won't need to log in again.\n")
        browser.close()


if __name__ == "__main__":
    main()
