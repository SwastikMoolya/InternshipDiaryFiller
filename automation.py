"""
automation.py — Launches run_automation.py as a subprocess.

This sidesteps the Streamlit + Windows asyncio conflict entirely:
Playwright runs in its own fresh Python process with no inherited event loop.
"""

import os
import sys
import json
import tempfile
import subprocess
import traceback


def run_automation(
    summary:       str,
    learnings:     str,
    selected_date,
    skills:        list[str],
    hours:         int  = 9,
    test_mode:     bool = True,
) -> dict:
    # ── Build args payload ────────────────────────────────────────────────────
    args = {
        "summary":       summary,
        "learnings":     learnings,
        "selected_date": selected_date.isoformat(),
        "skills":        skills,
        "hours":         hours,
        "test_mode":     test_mode,
    }

    # Write args to a temp JSON file so we don't hit shell quoting issues
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
        json.dump(args, f)
        args_file = f.name

    # Path to run_automation.py (same directory as this file)
    script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "run_automation.py")

    try:
        proc = subprocess.run(
            [sys.executable, script, args_file],
            capture_output=True,
            text=True,
        )

        # Clean up temp file
        os.unlink(args_file)

        # Parse result from stdout
        stdout = proc.stdout.strip()
        if stdout:
            # Last line should be the JSON result
            last_line = stdout.splitlines()[-1]
            try:
                return json.loads(last_line)
            except json.JSONDecodeError:
                pass

        # Non-zero exit or no JSON — return stderr as error
        return {
            "success":   False,
            "error":     proc.stderr.strip() or "Automation script exited with no output.",
            "traceback": proc.stderr.strip(),
        }

    except Exception as e:
        try:
            os.unlink(args_file)
        except Exception:
            pass
        return {
            "success":   False,
            "error":     str(e),
            "traceback": traceback.format_exc(),
        }
