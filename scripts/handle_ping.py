#!/usr/bin/env python3
"""Sanitize and record an issue-based guestbook ping into data/guestbook.json and README.md."""

from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

from generate import GUESTBOOK_PATH, README_PATH, render_guestbook, replace_block

MAX_LEN = 110


def write_output(key: str, value: str) -> None:
    out_file = os.environ.get("GITHUB_OUTPUT")
    if out_file:
        with open(out_file, "a", encoding="utf-8") as f:
            f.write(f"{key}={value}\n")


def extract_message(title: str, body: str) -> str:
    # Issue Forms format body as "### Message\n\n<text>"
    candidate = ""
    if body:
        lines = [ln.strip() for ln in body.splitlines()]
        filtered = [ln for ln in lines if ln and not ln.startswith("### ")]
        if filtered:
            candidate = filtered[0]
    if not candidate and title:
        candidate = re.sub(r"^ping:\s*", "", title, flags=re.IGNORECASE).strip()

    # Strip URLs, markdown links, HTML tags, backticks, and control chars
    candidate = re.sub(r"https?://\S+", "", candidate)
    candidate = re.sub(r"<[^>]+>", "", candidate)
    candidate = re.sub(r"[`\r\n\t]+", " ", candidate)
    candidate = re.sub(r"\s+", " ", candidate).strip()
    if len(candidate) > MAX_LEN:
        candidate = candidate[: MAX_LEN - 3].rstrip() + "..."
    return candidate


def main() -> None:
    author = re.sub(r"[^A-Za-z0-9-]", "", os.environ.get("ISSUE_AUTHOR", "")) or "guest"
    title = os.environ.get("ISSUE_TITLE", "")
    body = os.environ.get("ISSUE_BODY", "")

    msg = extract_message(title, body)
    if len(msg) < 2:
        write_output("accepted", "false")
        write_output("reason", "empty or link-only message")
        return

    entries = []
    if GUESTBOOK_PATH.exists():
        entries = json.loads(GUESTBOOK_PATH.read_text(encoding="utf-8"))

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    entries.append({"user": author, "date": today, "message": msg})
    entries = entries[-50:]

    GUESTBOOK_PATH.parent.mkdir(parents=True, exist_ok=True)
    GUESTBOOK_PATH.write_text(json.dumps(entries, indent=2) + "\n", encoding="utf-8")

    if README_PATH.exists():
        readme = README_PATH.read_text(encoding="utf-8")
        readme = replace_block(readme, "GUESTBOOK", render_guestbook())
        README_PATH.write_text(readme, encoding="utf-8")

    write_output("accepted", "true")
    write_output("reason", "ok")


if __name__ == "__main__":
    main()
