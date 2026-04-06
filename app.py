from __future__ import annotations

import hashlib
import random
import re
from dataclasses import dataclass
from typing import Any

from flask_cors import CORS
from flask import Flask, jsonify, request, send_from_directory


app = Flask(__name__, static_folder=".", static_url_path="")
CORS(app)


VALID_TONES = {"funny", "savage", "aesthetic"}
VALID_PLATFORMS = {"instagram", "linkedin", "youtube"}


def _normalize_topic(topic: str) -> str:
    topic = (topic or "").strip()
    return topic if topic else "your idea"


def _seeded_rand(topic: str, tone: str, platform: str) -> random.Random:
    # Deterministic output per (topic, tone, platform) so it feels stable across runs.
    digest = hashlib.sha256(f"{platform}:{tone}:{topic}".encode("utf-8")).digest()
    seed = int.from_bytes(digest[:4], "big", signed=False)
    return random.Random(seed)


def _normalize_platform(platform: str) -> str:
    platform = (platform or "").strip().lower()
    return platform if platform else "instagram"


def _slugify_hashtag(text: str) -> str:
    # Keep it simple: alnum only, no leading/trailing underscores/dashes.
    cleaned = re.sub(r"[^A-Za-z0-9]+", "", text).strip()
    return cleaned.lower()


def _tokenize_topic(topic: str) -> list[str]:
    words = re.findall(r"[A-Za-z0-9]+", topic.lower())
    # Filter out very short tokens to avoid ugly hashtags like #a #to #in.
    return [w for w in words if len(w) >= 2]


def _make_hashtags(topic: str, tone: str, platform: str) -> list[str]:
    tokens = _tokenize_topic(topic)

    limits_by_platform = {"instagram": 7, "linkedin": 5, "youtube": 5}
    limit = limits_by_platform.get(platform, 7)

    # Tone + platform-aware add-ons to make the output feel less generic.
    tone_tags_by_platform: dict[str, dict[str, list[str]]] = {
        "instagram": {
            "funny": ["#meme", "#lol", "#relatable", "#content"],
            "savage": ["#savage", "#nofilter", "#maincharacterenergy", "#bigenergy"],
            "aesthetic": ["#aesthetic", "#softvibes", "#vibes", "#artdirection"],
        },
        "linkedin": {
            "funny": ["#learning", "#growth", "#career", "#professional"],
            "savage": ["#leadership", "#highstandards", "#results", "#noExcuses"],
            "aesthetic": ["#creativity", "#clarity", "#purpose", "#craft"],
        },
        "youtube": {
            "funny": ["#howto", "#tutorial", "#explained"],
            "savage": ["#strategy", "#builddifferent", "#noFluff"],
            "aesthetic": ["#vibes", "#slowtech", "#intentional"],
        },
    }

    candidates: list[str] = []
    seen: set[str] = set()

    def add(tag: str) -> None:
        if not tag:
            return
        if tag.startswith("#"):
            tag = tag[1:]
        slug = _slugify_hashtag(tag)
        if not slug:
            return
        full = f"#{slug}"
        if full in seen:
            return
        seen.add(full)
        candidates.append(full)

    # Single-word tags (first few meaningful tokens).
    for w in tokens[:4]:
        add(w)

    # Combined tags (e.g. "coffee shop" -> #coffeeshop).
    if len(tokens) >= 2:
        for n in (2, 3):
            if len(tokens) >= n:
                add("".join(tokens[:n]))

    # Add a few tone tags (platform aware).
    for t in tone_tags_by_platform.get(platform, {}).get(tone, []):
        add(t)

    platform_addons: dict[str, list[str]] = {
        "instagram": ["#reels"],
        "linkedin": ["#networking"],
        "youtube": ["#youtube", "#watchtime"],
    }
    for t in platform_addons.get(platform, []):
        add(t)

    # If topic is empty/short, keep it from returning just tone tags.
    if not candidates:
        add("captiongenerator")

    return candidates[:limit]


@dataclass(frozen=True)
class StylePack:
    captions: list[str]
    hooks: list[str]


STYLE_BY_PLATFORM_TONE: dict[str, dict[str, StylePack]] = {
    "instagram": {
        "funny": StylePack(
            captions=[
                "POV: {topic} is suddenly my personality.",
                "If {topic} is a problem, I am apparently the solution.",
                "{topic} in my camera roll like it's a love story.",
                "I told my feed 'no more {topic}'... it disagreed.",
                "Me + {topic} = a problem for my schedule.",
            ],
            hooks=[
                "One more scroll. Then maybe I'll stop.",
                "Not me obsessed already...",
                "Be real: you want this energy.",
                "This is your sign. No notes.",
                "Hold on... why is this so good?",
            ],
        ),
        "savage": StylePack(
            captions=[
                "Doing {topic} like it runs on confidence.",
                "{topic} so good it should be illegal.",
                "I don't chase {topic}. I attract it.",
                "{topic}: unbothered. unreasonably good.",
                "Respectfully, you can't compete with my {topic} era.",
            ],
            hooks=[
                "Say less. Watch what happens.",
                "You felt that? Good.",
                "No excuses. Just {topic}.",
                "Stay dangerous.",
                "Main character energy only.",
            ],
        ),
        "aesthetic": StylePack(
            captions=[
                "Soft light, {topic}, and a quieter kind of magic.",
                "{topic} in slow motion.",
                "Aesthetic note: keep it simple with {topic}.",
                "Let {topic} be the whole vibe.",
                "Warm tones, {topic}, and a little bit of peace.",
            ],
            hooks=[
                "Stay for the vibe.",
                "Breathe in. Keep it gentle.",
                "Golden hours only.",
                "This feeling looks like {topic}.",
                "A little softer today.",
            ],
        ),
    },
    "linkedin": {
        "funny": StylePack(
            captions=[
                "Quick reminder: {topic} is worth the effort (yes, even now).",
                "Working on {topic} one iteration at a time.",
                "Learning from {topic} and leveling up.",
                "Investing in {topic} because outcomes come later.",
                "Small wins in {topic} add up faster than you think.",
            ],
            hooks=[
                "What's one thing you learned about {topic} lately?",
                "Curious: how are you applying {topic} this week?",
                "Let's compare notes on {topic}.",
                "Share your best tip for {topic}.",
                "What's your biggest takeaway from {topic}?",
            ],
        ),
        "savage": StylePack(
            captions=[
                "Stop tolerating mediocre {topic}. Raise the standard.",
                "{topic} isn't optional if results matter.",
                "If you're serious about growth, lead with {topic}.",
                "Hard truth: you won't get better at {topic} by avoiding it.",
                "{topic}: consistent effort, measurable progress.",
            ],
            hooks=[
                "Be honest: are you acting on {topic}?",
                "No excuses. Just execution on {topic}.",
                "Read that twice. Then do the work.",
                "If it matters, show up for {topic}.",
                "Let's see the results for {topic}.",
            ],
        ),
        "aesthetic": StylePack(
            captions=[
                "Where purpose meets progress: {topic}.",
                "{topic}, refined with clarity and consistency.",
                "A calmer approach to improving {topic}.",
                "Design thinking for {topic}.",
                "Less noise. Better {topic}.",
            ],
            hooks=[
                "Let's build something sustainable with {topic}.",
                "Clarity beats chaos in {topic}.",
                "Focus on the process for {topic}.",
                "Small steps, thoughtful {topic}.",
                "Keep it intentional: {topic}.",
            ],
        ),
    },
    "youtube": {
        "funny": StylePack(
            captions=[
                "You asked for {topic} - here's the real deal.",
                "Today we're breaking down {topic} (no fluff).",
                "{topic} explained in 10 minutes (for real).",
                "If you're stuck on {topic}, start here.",
                "Let's turn your questions about {topic} into answers.",
            ],
            hooks=[
                "Stick around - this part matters.",
                "Don't blink; the trick is simple.",
                "Watch till the end for the best {topic} tip.",
                "You might need this for your next step.",
                "Here's where it clicks: {topic}.",
            ],
        ),
        "savage": StylePack(
            captions=[
                "We're doing {topic} the hard way so you do it right.",
                "If {topic} confused you, this video fixes it.",
                "Cut the excuses. Let's build {topic}.",
                "{topic}: brutal honesty, practical steps.",
                "Stop guessing. Execute {topic}.",
            ],
            hooks=[
                "Watch till the end - you'll get it.",
                "No fluff. Just results for {topic}.",
                "You can do this - after you stop overthinking {topic}.",
                "Take action today: {topic}.",
                "Respectfully, learn fast or stay stuck.",
            ],
        ),
        "aesthetic": StylePack(
            captions=[
                "Let {topic} breathe, then we make it click.",
                "Slow, steady, and intentional: {topic}.",
                "A thoughtful walkthrough of {topic}.",
                "Quality vibes only for {topic}.",
                "The calm way to master {topic}.",
            ],
            hooks=[
                "Breathe in. Then learn {topic} with me.",
                "Stay with it; {topic} unfolds.",
                "The soft approach still wins: {topic}.",
                "Watch closely - {topic} details matter.",
                "When you're ready, let's do {topic}.",
            ],
        ),
    },
}


def generate(topic: str, tone: str, platform: str) -> dict[str, Any]:
    topic_norm = _normalize_topic(topic)
    platform_norm = _normalize_platform(platform)
    pack = STYLE_BY_PLATFORM_TONE[platform_norm][tone]
    rng = _seeded_rand(topic_norm, tone, platform_norm)

    caption_template = rng.choice(pack.captions)
    hook_template = rng.choice(pack.hooks)
    caption = caption_template.format(topic=topic_norm)
    hook = hook_template.format(topic=topic_norm)

    return {
        "caption": caption,
        "hashtags": _make_hashtags(topic_norm, tone=tone, platform=platform_norm),
        "hook": hook,
    }


@app.route('/')
def home():
    return send_from_directory(".", "index.html")


@app.post("/generate")
def generate_endpoint():
    """
    POST /generate
    
    Request JSON:
    {
      "topic": "string (required)",
      "tone": "funny | savage | aesthetic (required)",
      "platform": "instagram | linkedin | youtube (optional, defaults to instagram)"
    }
    
    Response JSON:
    {
      "caption": "string",
      "hashtags": ["string", ...],
      "hook": "string"
    }
    """
    payload = request.get_json(silent=True) or {}
    topic = payload.get("topic", "")
    tone = payload.get("tone", "")
    tone = (tone or "").strip().lower()
    platform = payload.get("platform", "instagram")
    platform = (platform or "").strip().lower()

    if tone not in VALID_TONES:
        return jsonify({"error": "tone must be one of: funny, savage, aesthetic"}), 400
    if platform not in VALID_PLATFORMS:
        return jsonify({"error": "platform must be one of: instagram, linkedin, youtube"}), 400

    result = generate(topic=topic, tone=tone, platform=platform)
    return jsonify(result), 200


if __name__ == "__main__":
    # Start local dev server
    app.run(host="0.0.0.0", port=5000, debug=True)

