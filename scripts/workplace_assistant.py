#!/usr/bin/env python3
"""Deterministic workplace assistant utilities for the Atlas Agent Skill.

Reads one JSON object from stdin and writes one JSON object to stdout.
Supported actions: email, meeting, planner, research.
"""

import json
import sys
from datetime import datetime, timedelta


def text(value, fallback=""):
    return str(value).strip() if value is not None else fallback


def email(payload):
    topic = text(payload.get("topic"), "our upcoming project")
    audience = text(payload.get("audience"), "Team")
    goal = text(payload.get("goal"), "align on next steps")
    sender = text(payload.get("sender_name"), "Your name")
    tone = text(payload.get("tone"), "professional").lower()

    openers = {
        "professional": "I hope this message finds you well.",
        "friendly": "Hope you're having a great day!",
        "persuasive": "I wanted to share an opportunity that could benefit the team.",
        "apologetic": "Thank you for your patience, and I apologize for the inconvenience.",
        "urgent": "I'm reaching out because this matter needs prompt attention.",
    }
    closers = {
        "professional": "Please let me know if you have any questions.",
        "friendly": "Looking forward to hearing your thoughts!",
        "persuasive": "I'd be glad to discuss the details and answer any questions.",
        "apologetic": "Thank you for your understanding.",
        "urgent": "Please let me know your availability today.",
    }

    opener = openers.get(tone, openers["professional"])
    closer = closers.get(tone, closers["professional"])
    body = "\n\n".join([
        f"Dear {audience},",
        opener,
        f"I'm writing to {goal.lower()} regarding {topic}.",
        f"Please review the proposed approach and confirm the priorities, timeline, and any constraints.",
        closer,
        f"Best regards,\n{sender}",
    ])

    return {
        "subject": f"{topic} — next steps",
        "body": body,
        "word_count": len(body.split()),
    }


def meeting(payload):
    transcript = text(payload.get("transcript"))
    title = text(payload.get("meeting_title"), "Team Meeting")

    if not transcript:
        raise ValueError("A transcript or meeting notes string is required")

    sentences = [
        part.strip()
        for part in transcript.replace("\n", " ").replace("•", ".").split(".")
        if part.strip()
    ]

    key_points = [
        sentence
        for sentence in sentences
        if any(word in sentence.lower() for word in (
            "will", "should", "needs", "plan", "decide", "agree", "review", "update"
        ))
    ][:5]

    action_items = []
    for sentence in sentences:
        lower = sentence.lower()
        if any(word in lower for word in (
            "should", "will", "needs to", "must", "follow up", "send", "prepare", "review", "schedule"
        )):
            action_items.append({
                "task": sentence.strip(),
                "owner": "unspecified",
                "deadline": "unspecified",
            })
        if len(action_items) == 5:
            break

    decisions = [
        sentence for sentence in sentences
        if any(word in sentence.lower() for word in ("decided", "approved", "agreed"))
    ][:5]

    return {
        "meeting_title": title,
        "summary": " ".join(sentences[:3]) if sentences else "No meeting content provided.",
        "key_points": key_points,
        "decisions": decisions,
        "action_items": action_items,
    }


def minutes(value):
    try:
        hour, minute = text(value, "09:00").split(":", 1)
        return int(hour) * 60 + int(minute)
    except (ValueError, TypeError):
        raise ValueError("Times must use HH:MM format")


def clock(value):
    value %= 24 * 60
    return f"{value // 60:02d}:{value % 60:02d}"


def planner(payload):
    start = minutes(payload.get("work_start", "09:00"))
    end = minutes(payload.get("work_end", "17:00"))

    if end <= start:
        raise ValueError("work_end must be later than work_start")

    tasks = payload.get("tasks")
    if not isinstance(tasks, list):
        raise ValueError("tasks must be a JSON array")

    priority_rank = {"high": 0, "medium": 1, "low": 2}
    energy_rank = {"focus": 0, "communication": 1, "routine": 2}

    ordered = sorted(tasks, key=lambda task: (
        priority_rank.get(text(task.get("priority"), "medium").lower(), 1),
        energy_rank.get(text(task.get("energy"), "routine").lower(), 2),
        text(task.get("due")),
    ))

    schedule = []
    cursor = start
    lunch_added = False

    for task in ordered:
        if not lunch_added and cursor >= 12 * 60:
            schedule.append({
                "time": clock(cursor),
                "end": clock(cursor + 60),
                "title": "Lunch break",
                "priority": "low",
                "energy": "routine",
                "duration_min": 60,
            })
            cursor += 60
            lunch_added = True

        title = text(task.get("title"), "Untitled task")
        duration = int(task.get("duration_min", 30))
        if duration <= 0:
            raise ValueError(f"Duration must be positive for task: {title}")

        if cursor + duration > end:
            continue

        schedule.append({
            "time": clock(cursor),
            "end": clock(cursor + duration),
            "title": title,
            "priority": text(task.get("priority"), "medium").lower(),
            "energy": text(task.get("energy"), "routine").lower(),
            "duration_min": duration,
        })
        cursor += duration

        if text(task.get("energy"), "routine").lower() == "focus" and cursor < end:
            cursor += 5

    scheduled_ids = {item["title"] for item in schedule if item["title"] != "Lunch break"}
    unscheduled = [task["title"] for task in ordered if text(task.get("title"), "Untitled task") not in scheduled_ids]

    return {
        "schedule": schedule,
        "unscheduled": unscheduled,
        "total_scheduled_min": sum(
            item["duration_min"] for item in schedule
        ),
    }


def research(payload):
    topic = text(payload.get("topic"), "the requested topic")
    depth = text(payload.get("depth"), "standard").lower()
    if depth not in {"brief", "standard", "deep"}:
        depth = "standard"

    return {
        "topic": topic,
        "depth": depth,
        "instructions": (
            f"Research '{topic}' at a {depth} depth. Use an approved search or page/PDF-fetching tool "
            "for current or externally verifiable information. Present sourced facts separately "
            "from analysis and cite any sources returned."
        ),
        "required_sections": [
            "overview",
            "key_insights",
            "key_terms",
            "summary",
            "follow_up_questions",
        ],
    }


def main():
    try:
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else {}
        action = text(payload.get("action")).lower()

        handlers = {
            "email": email,
            "meeting": meeting,
            "planner": planner,
            "research": research,
        }

        if action not in handlers:
            raise ValueError("action must be one of: email, meeting, planner, research")

        result = handlers[action](payload)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
