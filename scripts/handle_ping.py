#!/usr/bin/env python3
"""Sanitize and execute an issue-based terminal command (ping, rps, coffee)."""

from __future__ import annotations

import json
import os
import re
import secrets
from datetime import datetime, timedelta, timezone

from generate import (
    GUESTBOOK_PATH,
    README_PATH,
    TERMINAL_STATE_PATH,
    load_terminal_state,
    render_guestbook,
    render_terminal_svgs,
    replace_block,
)

MAX_LEN = 90
WIB = timezone(timedelta(hours=7))
RPS_MOVES = ("rock", "paper", "scissors")
RPS_ALIAS = {"r": "rock", "p": "paper", "s": "scissors"}
RPS_BEATS = {"rock": "scissors", "paper": "rock", "scissors": "paper"}


def write_output(key: str, value: str) -> None:
    out_file = os.environ.get("GITHUB_OUTPUT")
    if out_file:
        clean = value.replace("\n", " ").strip()
        with open(out_file, "a", encoding="utf-8") as f:
            f.write(f"{key}={clean}\n")


def sanitize_text(raw: str) -> str:
    txt = re.sub(r"https?://\S+", "", raw or "")
    txt = re.sub(r"<[^>]+>", "", txt)
    txt = re.sub(r"[`\r\n\t]+", " ", txt)
    txt = re.sub(r"\s+", " ", txt).strip()
    if len(txt) > MAX_LEN:
        txt = txt[: MAX_LEN - 3].rstrip() + "..."
    return txt


def extract_raw(title: str, body: str) -> str:
    t = re.sub(r"^(ping|cmd):\s*", "", title or "", flags=re.IGNORECASE).strip()
    # Prefer direct cmd: title for 1-click links like "cmd: rps rock" or "cmd: coffee"
    if (title or "").lower().startswith("cmd:") and t:
        return t
    if body:
        lines = [ln.strip() for ln in body.splitlines()]
        filtered = [ln for ln in lines if ln and not ln.startswith("### ")]
        if filtered:
            return filtered[0]
    return t


def main() -> None:
    author = re.sub(r"[^A-Za-z0-9-]", "", os.environ.get("ISSUE_AUTHOR", "")) or "guest"
    title = os.environ.get("ISSUE_TITLE", "")
    body = os.environ.get("ISSUE_BODY", "")

    raw = sanitize_text(extract_raw(title, body))
    lower = raw.lower()
    now_wib = datetime.now(WIB)
    today = now_wib.strftime("%Y-%m-%d")

    state = load_terminal_state()
    stats = state.setdefault("stats", {})
    stats.setdefault("pings", 0)
    stats.setdefault("coffees", 0)
    stats.setdefault("rps_visitor_wins", 0)
    stats.setdefault("rps_bot_wins", 0)
    stats.setdefault("rps_draws", 0)
    history = state.setdefault("history", [])

    # Command 1: Rock Paper Scissors
    rps_match = re.match(r"^(?:\$\s*)?rps\s+([a-z]+)$", lower)
    if rps_match:
        move = RPS_ALIAS.get(rps_match.group(1), rps_match.group(1))
        if move not in RPS_MOVES:
            write_output("accepted", "false")
            write_output("reason", "use: rps rock | paper | scissors")
            return
        bot_move = secrets.choice(RPS_MOVES)
        if move == bot_move:
            stats["rps_draws"] += 1
            outcome = "draw"
            verdict = "draw"
        elif RPS_BEATS[move] == bot_move:
            stats["rps_visitor_wins"] += 1
            outcome = "win"
            verdict = "you win"
        else:
            stats["rps_bot_wins"] += 1
            outcome = "loss"
            verdict = "bot wins"

        score = f"{stats['rps_visitor_wins']}W-{stats['rps_bot_wins']}L-{stats['rps_draws']}D"
        output = f"bot threw {bot_move} -> {verdict}! (scoreboard: {score})"
        history.append(
            {
                "user": author,
                "date": today,
                "cmd": f"rps {move}",
                "output": output,
                "outcome": outcome,
            }
        )
        reply = f"`@{author} $ rps {move}` -> **{output}**"

    # Command 2: Coffee counter
    elif re.match(r"^(?:\$\s*)?(?:coffee|brew)(?:\s+.*)?$", lower):
        stats["coffees"] += 1
        cup_num = stats["coffees"]
        wib_clock = now_wib.strftime("%H:%M WIB")
        output = f"brewed cup #{cup_num} at {wib_clock}"
        history.append(
            {
                "user": author,
                "date": today,
                "cmd": "coffee --brew",
                "output": output,
                "outcome": "win",
            }
        )
        reply = f"`@{author} $ coffee --brew` -> **{output}**"

    # Command 3: Ping / Guestbook note
    else:
        msg = re.sub(r"^(?:\$\s*)?ping\s+", "", raw, flags=re.IGNORECASE).strip()
        if len(msg) < 2:
            write_output("accepted", "false")
            write_output("reason", "empty or link-only message")
            return
        stats["pings"] += 1
        history.append(
            {
                "user": author,
                "date": today,
                "cmd": "ping",
                "output": msg,
                "outcome": "",
            }
        )
        # Also keep legacy guestbook.json synced
        gb = []
        if GUESTBOOK_PATH.exists():
            gb = json.loads(GUESTBOOK_PATH.read_text(encoding="utf-8"))
        gb.append({"user": author, "date": today, "message": msg})
        GUESTBOOK_PATH.write_text(json.dumps(gb[-50:], indent=2) + "\n", encoding="utf-8")
        reply = f"Logged `@{author}` to `ayash13-sh`: `{msg}`"

    state["history"] = history[-40:]
    TERMINAL_STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    TERMINAL_STATE_PATH.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")

    render_terminal_svgs(state)
    if README_PATH.exists():
        readme = README_PATH.read_text(encoding="utf-8")
        readme = replace_block(readme, "GUESTBOOK", render_guestbook())
        README_PATH.write_text(readme, encoding="utf-8")

    write_output("accepted", "true")
    write_output("reply", reply)


if __name__ == "__main__":
    main()
