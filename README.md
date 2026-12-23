# Content Pipeline CLI

An automation tool that turns raw content ideas into a scored, scheduled
posting plan: deduplication, hook scoring, caption + hashtag generation, and
date scheduling, exported as JSON or CSV. **Python 3.10+, standard library
only**, with a unit test suite.

It is built for a real workflow — planning a daily short-form video series —
and includes a clean seam (`enrich()` in `pipeline.py`) where an LLM API call
can replace the rule-based caption generator without changing the rest of
the pipeline.

## Features

- Load ideas from JSON (objects with title/topic/platform/notes) or plain text
- Case/punctuation-insensitive deduplication
- Hook scoring (0–100): curiosity words, numbers, questions, readable length
- Caption + hashtag generation per platform (YouTube/Facebook/TikTok/Instagram)
- Scheduling: highest-scored ideas first, configurable posts per day
- JSON and CSV export for spreadsheets or downstream automation

## Setup

No dependencies. From this directory:

```bash
# run the tests
python3 -m unittest discover -s tests -v

# run the CLI on the sample ideas
PYTHONPATH=src python3 -m content_pipeline.cli examples/ideas.json --start 2026-12-24
PYTHONPATH=src python3 -m content_pipeline.cli examples/ideas.json --format csv --out plan.csv

# or install it as a command
pip install .
content-pipeline examples/ideas.json --per-day 2
```

## Input format

```json
[
  {"title": "How to learn anything fast: 5 proven steps?",
   "topic": "learning study skills", "platform": "facebook",
   "notes": "Optional context for the caption."}
]
```

## Tests

8 unit tests covering loading (JSON/text/invalid), deduplication, hook
scoring, hashtags, scheduling order, and both exporters.

## Screenshot

Terminal tool — a screenshot of the CLI producing the CSV plan from
`examples/ideas.json` (note the duplicate idea being removed automatically)
shows it best.
