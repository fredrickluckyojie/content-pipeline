"""Core pipeline logic: load ideas, dedupe, score hooks, build captions, schedule.

Pure standard library. The scoring/caption steps are deterministic rules today;
the `enrich` seam is where an LLM API call would plug in (see README).
"""
from __future__ import annotations

import csv
import io
import json
import re
from dataclasses import asdict, dataclass, field
from datetime import date, timedelta

HOOK_WORDS = {
    "how", "why", "secret", "never", "stop", "mistake", "mistakes", "proven",
    "fast", "free", "best", "worst", "truth", "nobody", "everyone", "before",
    "after", "vs", "challenge", "transform", "results",
}


@dataclass
class Idea:
    title: str
    topic: str = ""
    platform: str = "youtube"
    notes: str = ""
    score: int = 0
    caption: str = ""
    hashtags: list[str] = field(default_factory=list)
    scheduled_for: str = ""


def normalize_title(title: str) -> str:
    return re.sub(r"[^a-z0-9 ]", "", title.lower()).strip()


def load_ideas(text: str, fmt: str = "json") -> list[Idea]:
    """Load ideas from a JSON list or a plain-text file (one idea per line)."""
    if fmt == "json":
        raw = json.loads(text)
        if not isinstance(raw, list):
            raise ValueError("JSON input must be a list of idea objects.")
        ideas = []
        for item in raw:
            if isinstance(item, str):
                ideas.append(Idea(title=item))
            elif isinstance(item, dict) and item.get("title"):
                ideas.append(Idea(
                    title=str(item["title"]),
                    topic=str(item.get("topic", "")),
                    platform=str(item.get("platform", "youtube")),
                    notes=str(item.get("notes", "")),
                ))
            else:
                raise ValueError(f"Each idea needs a 'title': {item!r}")
        return ideas
    if fmt == "text":
        return [Idea(title=line.strip()) for line in text.splitlines() if line.strip()]
    raise ValueError(f"Unknown format: {fmt}")


def dedupe(ideas: list[Idea]) -> list[Idea]:
    seen: set[str] = set()
    out: list[Idea] = []
    for idea in ideas:
        key = normalize_title(idea.title)
        if key and key not in seen:
            seen.add(key)
            out.append(idea)
    return out


def score_hook(title: str) -> int:
    """Score a title/hook 0-100 on curiosity, specificity and length."""
    words = normalize_title(title).split()
    if not words:
        return 0
    score = 40
    score += min(25, 8 * sum(1 for w in words if w in HOOK_WORDS))
    if any(ch.isdigit() for ch in title):
        score += 10  # numbers promise specificity
    if "?" in title:
        score += 8   # open loop
    if 5 <= len(words) <= 12:
        score += 12  # readable at a glance
    elif len(words) > 16:
        score -= 10
    if title.strip().endswith("...") or "…" in title:
        score += 5   # curiosity gap
    return max(0, min(100, score))


def make_hashtags(idea: Idea, limit: int = 5) -> list[str]:
    tags: list[str] = []
    for source in (idea.topic, idea.title):
        for word in normalize_title(source).split():
            if len(word) > 3 and word not in tags:
                tags.append(word)
    base = {"youtube": "shorts", "facebook": "reels", "tiktok": "fyp", "instagram": "reels"}
    tags.append(base.get(idea.platform.lower(), "content"))
    return ["#" + t for t in tags[:limit]]


def make_caption(idea: Idea) -> str:
    lines = [idea.title.strip()]
    if idea.notes:
        lines.append(idea.notes.strip())
    lines.append("What do you think? Tell me in the comments.")
    lines.append(" ".join(make_hashtags(idea)))
    return "\n\n".join(lines)


def enrich(idea: Idea) -> Idea:
    """Score + caption one idea.

    AI-integration seam: replace the rule-based caption with an LLM call
    (e.g. POST to a chat-completions endpoint) behind an env-var API key,
    keeping this function signature so the rest of the pipeline is unchanged.
    """
    idea.score = score_hook(idea.title)
    idea.hashtags = make_hashtags(idea)
    idea.caption = make_caption(idea)
    return idea


def schedule(ideas: list[Idea], start: date, per_day: int = 1) -> list[Idea]:
    """Assign publish dates, highest-scored ideas first."""
    if per_day < 1:
        raise ValueError("per_day must be at least 1")
    ordered = sorted(ideas, key=lambda i: i.score, reverse=True)
    for idx, idea in enumerate(ordered):
        idea.scheduled_for = (start + timedelta(days=idx // per_day)).isoformat()
    return ordered


def run_pipeline(ideas: list[Idea], start: date, per_day: int = 1) -> list[Idea]:
    return schedule([enrich(i) for i in dedupe(ideas)], start, per_day)


def to_json(ideas: list[Idea]) -> str:
    return json.dumps([asdict(i) for i in ideas], indent=2, ensure_ascii=False)


def to_csv(ideas: list[Idea]) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["scheduled_for", "platform", "title", "score", "hashtags", "caption"])
    for i in ideas:
        writer.writerow([i.scheduled_for, i.platform, i.title, i.score, " ".join(i.hashtags), i.caption])
    return buf.getvalue()
