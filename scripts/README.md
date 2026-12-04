# Script usage

The optional `scripts/workplace_assistant.py` script provides deterministic email, meeting, planning, and research payload helpers.

## Requirements

- Python 3.8 or newer
- No third-party packages

## Usage

Pipe a JSON object to the script:

```bash
python3 scripts/workplace_assistant.py
```

Example email input:

```json
{
  "action": "email",
  "topic": "Quarterly review",
  "audience": "Project Team",
  "goal": "align on next steps",
  "tone": "professional",
  "sender_name": "Revelation"
}
```

Example meeting input:

```json
{
  "action": "meeting",
  "meeting_title": "Sprint Review",
  "transcript": "The team agreed to finalize the design review. Maya will prepare the report by Friday."
}
```

Example planner input:

```json
{
  "action": "planner",
  "work_start": "09:00",
  "work_end": "17:00",
  "tasks": [
    {
      "title": "Prepare quarterly report",
      "duration_min": 90,
      "priority": "high",
      "due": "Today",
      "energy": "focus"
    }
  ]
}
```

Example research input:

```json
{
  "action": "research",
  "topic": "Hybrid workplace productivity",
  "depth": "standard"
}
```

The script writes JSON to standard output. Errors are written to standard error as a JSON object with an `error` field.
