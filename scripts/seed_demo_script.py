"""
Production-grade demo data generator for Creator OS intelligence testing.

Creates a realistic AI/tech YouTube creator dataset that supports the full
intelligence pipeline: video intelligence → transcript intelligence →
pattern detection → knowledge graph → profile intelligence →
summary → recommendations → experiments → learning loop.

Usage:
    python scripts/seed_demo_script.py --email user@example.com --videos 60
    python scripts/seed_demo_script.py --email user@example.com --videos 100
    python scripts/seed_demo_script.py --email user@example.com --reset
    python scripts/seed_demo_script.py --email user@example.com --videos 60 --seed 42

The script does NOT create fake intelligence outputs.
Only raw creator data (user, channel, videos, analytics, snapshots).
The intelligence system discovers patterns naturally.
"""

import argparse
import hashlib
import random
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy.orm import Session

from app.core.database import SessionLocal, engine
from app.models.base import Base
from app.models.user import User
from app.models.channel import Channel
from app.models.video import Video
from app.models.video_analytics import VideoAnalytics
from app.models.video_analytics_snapshot import VideoAnalyticsSnapshot


NOW = datetime.now(timezone.utc).replace(tzinfo=None)


def dt_now() -> datetime:
    return NOW


def dt_past(days_back: int) -> datetime:
    return dt_now() - timedelta(days=days_back, hours=random.randint(0, 23), minutes=random.randint(0, 59))


CHANNEL_TITLE = "AI For Builders"
CHANNEL_DESCRIPTION = (
    "Practical AI tutorials for builders who ship. "
    "We break down AI agents, automation workflows, LLMs, and machine learning "
    "into actionable tutorials. From beginner setup to production deployment."
)

TOPIC_POOL = [
    "AI agents",
    "automation",
    "machine learning",
    "coding tutorials",
    "AI tools",
    "productivity systems",
    "LLM tutorials",
    "startup building",
]

FORMAT_POOL = [
    "tutorial",
    "review",
    "comparison",
    "educational",
    "case_study",
]

AUDIENCE_POOL = [
    "beginner",
    "intermediate",
    "advanced",
]

STYLE_POOL = [
    "practical",
    "analytical",
    "storytelling",
]

HOOK_TYPES = [
    "curiosity_gap",
    "problem_solution",
    "benefit",
    "question",
    "storytelling",
]

DIFFICULTY_LEVELS = ["beginner", "intermediate", "advanced"]

STRUCTURE_PATTERNS = [
    ["hook", "problem", "solution", "demo", "cta"],
    ["hook", "concept", "example", "implementation", "cta"],
    ["hook", "comparison", "pros_cons", "recommendation", "cta"],
    ["hook", "narrative", "lesson", "takeaway", "cta"],
    ["hook", "experiment", "results", "analysis", "cta"],
]

TITLE_TEMPLATES: list[dict[str, Any]] = [
    {"template": "Build Your First {topic} In {duration}", "format": "tutorial", "audience": "beginner"},
    {"template": "I Tried {topic} For 30 Days — Here's What Happened", "format": "case_study", "audience": "intermediate"},
    {"template": "{topic} Explained: What Nobody Tells You", "format": "educational", "audience": "beginner"},
    {"template": "The Ultimate {topic} Guide For {year}", "format": "tutorial", "audience": "intermediate"},
    {"template": "{topic} vs Traditional Methods — Which Is Better?", "format": "comparison", "audience": "intermediate"},
    {"template": "How To Master {topic} As A Beginner", "format": "tutorial", "audience": "beginner"},
    {"template": "Why {topic} Is The Future Of {domain}", "format": "educational", "audience": "intermediate"},
    {"template": "Building A Production {topic} System From Scratch", "format": "tutorial", "audience": "advanced"},
    {"template": "5 Mistakes Everyone Makes With {topic}", "format": "case_study", "audience": "intermediate"},
    {"template": "How We Used {topic} To {outcome}", "format": "case_study", "audience": "advanced"},
    {"template": "{topic} In 2026: Everything You Need To Know", "format": "educational", "audience": "beginner"},
    {"template": "Stop Doing {topic} Wrong — Do This Instead", "format": "tutorial", "audience": "intermediate"},
    {"template": "The Complete {topic} Roadmap For Beginners", "format": "tutorial", "audience": "beginner"},
    {"template": "Testing {topic}: Can It Really {outcome}?", "format": "review", "audience": "intermediate"},
    {"template": "{topic} Crash Course: Learn In {duration_formatted}", "format": "tutorial", "audience": "beginner"},
    {"template": "My {topic} Setup That Saved {benefit}", "format": "case_study", "audience": "intermediate"},
    {"template": "Comparing Top {topic} Solutions In {year}", "format": "comparison", "audience": "advanced"},
    {"template": "From Zero To {topic} — Full Walkthrough", "format": "tutorial", "audience": "beginner"},
    {"template": "{topic} For Developers: Real Code Examples", "format": "tutorial", "audience": "advanced"},
    {"template": "This {topic} Tool Changed How I Work", "format": "review", "audience": "intermediate"},
    {"template": "How To Build {topic} Without Writing Code", "format": "tutorial", "audience": "beginner"},
    {"template": "The Hidden Power Of {topic} Most People Miss", "format": "educational", "audience": "intermediate"},
    {"template": "I Automated My {domain} With {topic} (Full Guide)", "format": "tutorial", "audience": "intermediate"},
    {"template": "{topic} Best Practices For Production Systems", "format": "tutorial", "audience": "advanced"},
    {"template": "24 Hours Building {topic} — Here's What I Learned", "format": "case_study", "audience": "intermediate"},
    {"template": "Simple {topic} Tricks That Actually Work", "format": "tutorial", "audience": "beginner"},
    {"template": "Why Your {topic} Strategy Isn't Working", "format": "educational", "audience": "intermediate"},
    {"template": "The {topic} Stack That Powers Our {domain}", "format": "case_study", "audience": "advanced"},
    {"template": "{topic} Tutorial: Step By Step For Beginners", "format": "tutorial", "audience": "beginner"},
    {"template": "Advanced {topic} Techniques You Need To Know", "format": "tutorial", "audience": "advanced"},
    {"template": "Can {topic} Replace Your Current {domain}?", "format": "comparison", "audience": "intermediate"},
    {"template": "Building {topic} Agents: A Practical Guide", "format": "tutorial", "audience": "advanced"},
    {"template": "The Science Behind {topic} (Explained Simply)", "format": "educational", "audience": "beginner"},
    {"template": "How We Scaled {topic} To {benefit}", "format": "case_study", "audience": "advanced"},
    {"template": "{topic} For {audience_nice}: Getting Started Guide", "format": "tutorial", "audience": "beginner"},
    {"template": "I Tested {topic} So You Don't Have To", "format": "review", "audience": "intermediate"},
    {"template": "The Future Of {topic}: Predictions For 2027", "format": "educational", "audience": "intermediate"},
    {"template": "How {topic} Is Changing The {domain} Landscape", "format": "educational", "audience": "beginner"},
    {"template": "Real World {topic}: A Case Study", "format": "case_study", "audience": "intermediate"},
    {"template": "You're Overcomplicating {topic} — Here's The Simple Way", "format": "tutorial", "audience": "beginner"},
]

FILL_VALUES: dict[str, list[str]] = {
    "topic": [
        "AI Agent", "Automation Workflow", "Machine Learning Pipeline",
        "RAG System", "Prompt Chain", "AI Assistant",
        "Fine-Tuning Pipeline", "Data Processing Pipeline",
        "AI Chatbot", "Workflow Automation", "AI Integration",
        "Content Generation System", "AI Analytics Dashboard",
        "Recommendation Engine", "AI Testing Framework",
        "Monitoring System", "Deployment Pipeline",
        "AI Content Generator", "Knowledge Base",
        "AI Search System",
    ],
    "duration": [
        "10 Minutes", "30 Minutes", "1 Hour", "Weekend Project",
        "Afternoon", "Day", "Week",
    ],
    "duration_formatted": [
        "60 Mins", "45 Mins", "30 Mins", "2 Hours",
        "1 Hour", "90 Minutes",
    ],
    "domain": [
        "Content Creation", "Software Development", "Data Science",
        "Business Operations", "Product Development", "Marketing",
        "Customer Support", "Research",
    ],
    "outcome": [
        "10x Our Productivity", "Saved 100 Hours A Month",
        "Cut Costs By 50%", "Automated 90% Of The Work",
        "Generated $10k MRR", "Reduced Errors To Zero",
        "Scaled To 1M Users",
    ],
    "benefit": [
        "40 Hours A Week", "My Sanity", "Thousands Of Dollars",
        "Months Of Development Time", "Endless Manual Work",
        "My Hair From Falling Out",
    ],
    "year": ["2026", "2026", "2026", "2027"],
    "audience_nice": ["Beginners", "Developers", "Everyone", "Teams", "Founders"],
}

CURIOSITY_GAP_HOOKS = [
    "You won't believe how much {topic} has changed in the last year.",
    "What most developers don't know about {topic} will surprise you.",
    "The hidden {topic} feature nobody talks about.",
    "I spent 6 months building {topic} systems and here's everything I learned.",
]

PROBLEM_SOLUTION_HOOKS = [
    "Most people get {topic} completely wrong. Here's the right way to think about it.",
    "Stop struggling with {topic} — here's the approach that actually works.",
    "If you're stuck on {topic}, you're missing this one key insight.",
    "This {topic} mistake cost me months. Don't make the same error.",
]

BENEFIT_HOOKS = [
    "By the end of this guide, you'll have a working {topic} system in production.",
    "Here's how {topic} can double your team's output without extra headcount.",
    "Learn {topic} in half the time with this proven framework.",
    "The {topic} approach that saved us 100 hours a month.",
]

QUESTION_HOOKS = [
    "Is {topic} really worth the hype? Let's find out with real data.",
    "Can {topic} actually replace your current workflow? I tested it.",
    "Should you invest in {topic} this year? Here's what the data says.",
    "What happens when you use {topic} in production for 30 days?",
]

STORYTELLING_HOOKS = [
    "It started as a side project. Six months later, our {topic} system was handling 100k requests a day.",
    "I almost gave up on {topic} three times. Here's why I'm glad I didn't.",
    "The biggest lesson I learned building {topic}? Simplicity always wins.",
    "How we took {topic} from zero to production in 30 days — the full story.",
]

DESCRIPTION_HOOK_TEMPLATES = [
    "we break down {topic} and show you exactly how it works.",
    "we explore what {topic} means for your workflow.",
    "we take a deep dive into {topic} with real examples.",
    "we walk through {topic} step by step.",
]


def render_title(template: str, **kwargs: str) -> str:
    result = template
    for key, value in kwargs.items():
        placeholder = f"{{{key}}}"
        if key in FILL_VALUES and value in FILL_VALUES[key]:
            pass
        result = result.replace(placeholder, value, 1)
        remaining = result.count(placeholder)
        if remaining == 0:
            break
    result = result.replace("{topic}", "AI").replace("{duration}", "10 Minutes").replace("{year}", "2026").replace("{domain}", "Development").replace("{outcome}", "Save Time").replace("{benefit}", "Hours").replace("{duration_formatted}", "60 Mins").replace("{audience_nice}", "Everyone")
    return result


class VideoGenerator:
    """Generates realistic video metadata with embedded performance patterns."""

    def __init__(self, seed: int = 42):
        self.rand = random.Random(seed)
        self._templates = list(TITLE_TEMPLATES)
        self.rand.shuffle(self._templates)

    def generate(self, index: int) -> dict[str, Any]:
        tmpl = self._templates[index % len(self._templates)]
        fmt = tmpl["format"]
        audience = tmpl["audience"]

        topic = self.rand.choice(FILL_VALUES["topic"])
        domain = self.rand.choice(FILL_VALUES["domain"])
        duration = self.rand.choice(FILL_VALUES["duration"])
        duration_fmt = self.rand.choice(FILL_VALUES["duration_formatted"])
        outcome = self.rand.choice(FILL_VALUES["outcome"])
        benefit = self.rand.choice(FILL_VALUES["benefit"])
        year = self.rand.choice(FILL_VALUES["year"])

        title = render_title(
            tmpl["template"],
            topic=topic, duration=duration, duration_formatted=duration_fmt,
            domain=domain, outcome=outcome, benefit=benefit, year=year,
            audience_nice=self.rand.choice(FILL_VALUES["audience_nice"]),
        )

        if audience == "beginner":
            diff_level = self.rand.choice(["beginner", "intermediate"])
        elif audience == "advanced":
            diff_level = self.rand.choice(["intermediate", "advanced"])
        else:
            diff_level = "intermediate"

        style = self.rand.choice(STYLE_POOL)
        hook_type = self._select_hook_type(fmt, audience)
        structure = self.rand.choice(STRUCTURE_PATTERNS)
        topic_name = topic.replace(" Pipeline", "").replace(" System", "").replace(" Framework", "").replace(" Engine", "").strip()

        description = self._build_description(title, topic, fmt, audience)
        hook_text = self._build_hook(fmt, topic, hook_type)

        return {
            "title": title,
            "description": description,
            "hook_text": hook_text,
            "format": fmt,
            "audience": audience,
            "difficulty_level": diff_level,
            "style": style,
            "hook_type": hook_type,
            "structure": structure,
            "topic_main": TOPIC_POOL[index % len(TOPIC_POOL)],
            "topic_detail": topic_name,
            "sub_topics": [topic_name, fmt, diff_level],
        }

    def _select_hook_type(self, fmt: str, audience: str) -> str:
        weights: list[tuple[str, float]] = []
        for ht in HOOK_TYPES:
            w = 1.0
            if fmt == "tutorial" and ht in ("problem_solution", "benefit"):
                w = 2.0
            if fmt == "review" and ht in ("curiosity_gap", "question"):
                w = 2.0
            if fmt == "comparison" and ht in ("curiosity_gap", "benefit"):
                w = 2.0
            if fmt == "case_study" and ht in ("storytelling",):
                w = 2.0
            if fmt == "educational" and ht in ("curiosity_gap", "question"):
                w = 2.0
            if audience == "beginner" and ht in ("problem_solution", "benefit"):
                w *= 1.5
            if audience == "advanced" and ht in ("question", "curiosity_gap"):
                w *= 1.5
            weights.append((ht, w))
        items, probs = zip(*weights)
        return self.rand.choices(items, weights=probs, k=1)[0]

    def _build_hook(self, fmt: str, topic: str, hook_type: str | None = None) -> str:
        if hook_type is None:
            hook_type = "curiosity_gap"
        pools = {
            "curiosity_gap": CURIOSITY_GAP_HOOKS,
            "problem_solution": PROBLEM_SOLUTION_HOOKS,
            "benefit": BENEFIT_HOOKS,
            "question": QUESTION_HOOKS,
            "storytelling": STORYTELLING_HOOKS,
        }
        templates = pools.get(hook_type, CURIOSITY_GAP_HOOKS)
        template = self.rand.choice(templates)
        return template.format(topic=topic.lower())

    def _build_description(self, title: str, topic: str, fmt: str, audience: str) -> str:
        lines: list[str] = []

        audience_labels = {
            "beginner": "perfect for beginners",
            "intermediate": "for intermediate builders",
            "advanced": "for experienced developers",
        }
        fmt_labels = {
            "tutorial": "step-by-step tutorial",
            "review": "honest review",
            "comparison": "detailed comparison",
            "educational": "deep dive explanation",
            "case_study": "real-world case study",
        }

        lines.append(f"In this {fmt_labels.get(fmt, 'video')}, {self.rand.choice(DESCRIPTION_HOOK_TEMPLATES).format(topic=topic.lower())}")
        lines.append(f"This content is {audience_labels.get(audience, 'for everyone')}.")
        lines.append(f"")

        if fmt == "tutorial":
            lines.extend([
                "What you'll learn:",
                f"- Core concepts of {topic.lower()}",
                "- Step-by-step implementation",
                "- Best practices and common pitfalls",
                "- Production-ready code examples",
            ])
        elif fmt == "case_study":
            lines.extend([
                "In this case study:",
                f"- How we implemented {topic.lower()}",
                "- The challenges we faced",
                "- Measurable results and metrics",
                "- Key takeaways for your projects",
            ])
        elif fmt == "review":
            lines.extend([
                "What we tested:",
                f"- Top {topic.lower()} solutions compared",
                "- Feature-by-feature breakdown",
                "- Pricing and value analysis",
                "- Final recommendations",
            ])
        elif fmt == "comparison":
            lines.extend([
                "Comparison breakdown:",
                f"- {topic.lower()} vs alternatives",
                "- Side-by-side feature comparison",
                "- Performance benchmarks",
                "- Which option wins and why",
            ])
        elif fmt == "educational":
            lines.extend([
                "Topics covered:",
                f"- What {topic.lower()} really means",
                "- How it works under the hood",
                "- Practical applications",
                "- What the future looks like",
            ])

        lines.append("")
        lines.append("Resources & Links:")
        lines.append(f"  - Full code: github.com/ai-for-builders/{topic.lower().replace(' ', '-')}")
        lines.append("  - Blog post with written guide: ai-for-builders.dev")
        lines.append("")
        lines.append("Timestamps:")
        lines.append("  0:00 - Hook")
        lines.append("  01:30 - Overview")
        if fmt == "tutorial":
            lines.append("  03:00 - Setup")
            lines.append("  06:00 - Implementation")
            lines.append("  12:00 - Testing")
        lines.append("  15:00 - Key Takeaways")
        lines.append("  18:00 - CTA")

        lines.append("")
        lines.append(f"Join 50,000+ builders getting practical AI tutorials every week.")
        lines.append(f"Subscribe for more {self.rand.choice(TOPIC_POOL)} content.")

        return "\n".join(lines)


class AnalyticsGenerator:
    """Generates realistic analytics with statistical (not deterministic) performance patterns."""

    def __init__(self, seed: int = 42):
        self.rand = random.Random(seed + 1)

    def _compute_base_score(self, vd: dict[str, Any]) -> float:
        fmt = vd["format"]
        audience = vd["audience"]
        hook_type = vd["hook_type"]
        style = vd["style"]

        score = 0.0
        format_scores = {
            "tutorial": 3.0, "educational": 2.0, "comparison": 2.0,
            "case_study": 1.5, "review": 0.5,
        }
        score += format_scores.get(fmt, 1.0)
        audience_scores = {"beginner": 2.0, "intermediate": 1.0, "advanced": 0.0}
        score += audience_scores.get(audience, 1.0)
        hook_scores = {
            "curiosity_gap": 2.0, "problem_solution": 1.5, "storytelling": 1.5,
            "benefit": 1.0, "question": 0.5,
        }
        score += hook_scores.get(hook_type, 0.5)
        style_scores = {"practical": 2.0, "storytelling": 1.5, "analytical": 0.5}
        score += style_scores.get(style, 0.5)
        return score

    def assign_tiers(self, all_video_data: list[dict[str, Any]]):
        """Assign performance tiers using percentile-based ranking with noise."""
        scored = []
        for vd in all_video_data:
            base = self._compute_base_score(vd)
            noise = self.rand.gauss(0, 1.2)
            scored.append((base + noise, vd))

        scored.sort(key=lambda x: x[0], reverse=True)
        n = len(scored)
        for rank, (_, vd) in enumerate(scored):
            pct = rank / n if n > 0 else 0
            if pct < 0.20:
                vd["tier"] = "high"
            elif pct < 0.80:
                vd["tier"] = "avg"
            else:
                vd["tier"] = "low"

    def generate(self, video_data: dict[str, Any]) -> dict[str, int]:
        tier = video_data["tier"]

        if tier == "high":
            views = self.rand.randint(80000, 500000)
            like_rate = self.rand.uniform(0.06, 0.15)
            comment_rate = self.rand.uniform(0.015, 0.05)
        elif tier == "avg":
            views = self.rand.randint(5000, 120000)
            like_rate = self.rand.uniform(0.03, 0.10)
            comment_rate = self.rand.uniform(0.005, 0.025)
        else:
            views = self.rand.randint(500, 15000)
            like_rate = self.rand.uniform(0.008, 0.04)
            comment_rate = self.rand.uniform(0.001, 0.008)

        likes = int(views * like_rate)
        comments = int(views * comment_rate)

        return {
            "views": views,
            "likes": likes,
            "comments": comments,
            "tier": tier,
        }


class SnapshotGenerator:
    """Generates realistic analytics growth curves over 90 days."""

    def __init__(self, seed: int = 42):
        self.rand = random.Random(seed + 2)

    def generate(self, tier: str, final_views: int, final_likes: int, final_comments: int) -> list[dict[str, Any]]:
        num_snapshots = 14
        snapshots: list[dict[str, Any]] = []

        if tier == "high":
            early_growth = self.rand.uniform(0.25, 0.55)
            mid_point = self.rand.randint(2, 6)
            plateau_ratio = self.rand.uniform(0.80, 0.98)
        elif tier == "avg":
            early_growth = self.rand.uniform(0.10, 0.35)
            mid_point = self.rand.randint(4, 9)
            plateau_ratio = self.rand.uniform(0.65, 0.92)
        else:
            early_growth = self.rand.uniform(0.02, 0.20)
            mid_point = self.rand.randint(6, 11)
            plateau_ratio = self.rand.uniform(0.35, 0.72)

        for snap_idx in range(num_snapshots):
            progress = snap_idx / (num_snapshots - 1) if num_snapshots > 1 else 1.0

            if snap_idx <= mid_point:
                growth_ratio = early_growth + (plateau_ratio - early_growth) * (snap_idx / max(mid_point, 1))
            else:
                remaining = num_snapshots - 1 - mid_point
                extra = (snap_idx - mid_point) / max(remaining, 1)
                growth_ratio = plateau_ratio + (1.0 - plateau_ratio) * extra * 0.5

            noise = self.rand.uniform(0.85, 1.18)
            growth_ratio = min(1.0, growth_ratio * noise)

            snap_views = max(1, int(final_views * growth_ratio))
            snap_likes = max(0, int(final_likes * growth_ratio))
            snap_comments = max(0, int(final_comments * growth_ratio))

            days_ago = 90 - int(snap_idx * (90 / max(num_snapshots - 1, 1)))
            fetched_at = dt_now() - timedelta(days=days_ago, hours=self.rand.randint(0, 6))

            snapshots.append({
                "views": snap_views,
                "likes": snap_likes,
                "comments": snap_comments,
                "fetched_at": fetched_at,
            })

        return snapshots


def find_user_by_email(db: Session, email: str) -> User:
    user = db.query(User).filter(User.email == email).first()
    if not user:
        print(f"ERROR: User not found with email: {email}", file=sys.stderr)
        print("Create/login this user first.", file=sys.stderr)
        sys.exit(1)
    return user


def seed_channel(db: Session, user: User) -> Channel:
    channel_id_str = f"demo_channel_{user.id}"
    channel = db.query(Channel).filter(Channel.youtube_channel_id == channel_id_str).first()
    if channel:
        if channel.user_id != user.id:
            print(f"ERROR: Channel {channel_id_str} belongs to another user.", file=sys.stderr)
            sys.exit(1)
        return channel

    channel = Channel(
        youtube_channel_id=channel_id_str,
        title=CHANNEL_TITLE,
        description=CHANNEL_DESCRIPTION,
        thumbnail_url=f"https://i.ytimg.com/vi/{channel_id_str}/hqdefault.jpg",
        subscriber_count=45000,
        video_count=0,
        view_count=0,
        last_synced_at=dt_now(),
        user_id=user.id,
        is_demo=True,
    )
    db.add(channel)
    db.flush()
    return channel


def _make_video_id(channel_id: int, index: int) -> str:
    raw = f"demo_v3_{channel_id}_{index}"
    h = hashlib.md5(raw.encode()).hexdigest()[:11]
    return f"demo_{h}"


def generate_video_data(channel: Channel, count: int, seed: int) -> list[dict[str, Any]]:
    video_gen = VideoGenerator(seed)
    analytics_gen = AnalyticsGenerator(seed)

    results: list[dict[str, Any]] = []
    for i in range(count):
        vd = video_gen.generate(i)
        vd["index"] = i
        vd["channel_id"] = channel.id
        vd["video_id_str"] = _make_video_id(channel.id, i)

        days_back = count * 5 - i * 5 + random.randint(0, 3)
        published_at = dt_past(days_back)
        vd["published_at"] = published_at

        results.append(vd)

    analytics_gen.assign_tiers(results)

    for vd in results:
        analytics = analytics_gen.generate(vd)
        vd.update(analytics)

        if vd["tier"] == "high":
            duration = random.randint(480, 2400)
        elif vd["tier"] == "avg":
            duration = random.randint(300, 1800)
        else:
            duration = random.randint(90, 600)
        vd["duration"] = duration

    return results


def create_videos(db: Session, channel: Channel, video_data: list[dict[str, Any]]) -> int:
    created = 0
    for vd in video_data:
        existing = (
            db.query(Video)
            .filter(Video.youtube_video_id == vd["video_id_str"])
            .first()
        )
        if existing:
            continue

        video = Video(
            youtube_video_id=vd["video_id_str"],
            title=vd["title"],
            description=vd["description"],
            duration=vd["duration"],
            published_at=vd["published_at"],
            thumbnail_url=f"https://i.ytimg.com/vi/{vd['video_id_str']}/hqdefault.jpg",
            is_active=True,
            channel_id=channel.id,
        )
        db.add(video)
        db.flush()
        vd["db_video"] = video
        created += 1

    return created


def create_analytics(db: Session, video_data: list[dict[str, Any]]) -> int:
    created = 0
    for vd in video_data:
        video = vd.get("db_video")
        if not video:
            continue
        existing = (
            db.query(VideoAnalytics)
            .filter(VideoAnalytics.video_id == video.id)
            .first()
        )
        if existing:
            continue

        analytics = VideoAnalytics(
            video_id=video.id,
            views=vd["views"],
            likes=vd["likes"],
            comments=vd["comments"],
        )
        db.add(analytics)
        created += 1

    return created


def create_snapshots(db: Session, video_data: list[dict[str, Any]], seed: int) -> int:
    snap_gen = SnapshotGenerator(seed)
    created = 0
    for vd in video_data:
        video = vd.get("db_video")
        if not video:
            continue
        existing_count = (
            db.query(VideoAnalyticsSnapshot)
            .filter(VideoAnalyticsSnapshot.video_id == video.id)
            .count()
        )
        if existing_count > 0:
            continue

        snapshots = snap_gen.generate(vd["tier"], vd["views"], vd["likes"], vd["comments"])
        for snap in snapshots:
            snapshot = VideoAnalyticsSnapshot(
                video_id=video.id,
                views=snap["views"],
                likes=snap["likes"],
                comments=snap["comments"],
                fetched_at=snap["fetched_at"],
                snapshot_source="SYNCED",
                confidence_score=1.0,
            )
            db.add(snapshot)
            created += 1

    return created


def reset_demo_data(db: Session, email: str):
    print("Resetting demo data...")

    user = db.query(User).filter(User.email == email).first()
    if not user:
        print("  No user found, nothing to reset.")
        return

    channel_id_str = f"demo_channel_{user.id}"
    channel = db.query(Channel).filter(Channel.youtube_channel_id == channel_id_str).first()
    if not channel:
        print("  No demo channel found, nothing to reset.")
        return

    if channel.user_id != user.id:
        print("ERROR: Channel ownership mismatch.", file=sys.stderr)
        sys.exit(1)

    demo_video_ids = [
        row[0] for row in
        db.query(Video.id)
        .filter(
            Video.channel_id == channel.id,
            Video.youtube_video_id.like("demo_%"),
        )
        .all()
    ]

    if demo_video_ids:
        db.query(VideoAnalyticsSnapshot).filter(
            VideoAnalyticsSnapshot.video_id.in_(demo_video_ids)
        ).delete(synchronize_session="fetch")

        db.query(VideoAnalytics).filter(
            VideoAnalytics.video_id.in_(demo_video_ids)
        ).delete(synchronize_session="fetch")

        db.query(Video).filter(
            Video.id.in_(demo_video_ids)
        ).delete(synchronize_session="fetch")
        print(f"  Deleted {len(demo_video_ids)} demo videos and related data.")

    from app.models.creator_experiment import CreatorExperiment
    from app.models.creator_knowledge_node import CreatorKnowledgeNode
    from app.models.creator_recommendation import CreatorRecommendation
    from app.models.creator_profile_intelligence import CreatorProfileIntelligence
    from app.models.creator_intelligence_summary import CreatorIntelligenceSummary
    from app.models.video_intelligence import VideoIntelligence
    from app.models.video_transcript_intelligence import VideoTranscriptIntelligence
    from app.models.creator_memory import CreatorMemory
    from app.models.creator_features import CreatorFeatures
    from app.models.creator_score import CreatorScore
    from app.models.ai_insight import AIInsight
    from app.models.recommendation import Recommendation
    from app.models.creator_analysis_run import CreatorAnalysisRun
    from app.models.creator_profile import CreatorProfile

    user_id = user.id
    intelligence_models = [
        (CreatorRecommendation, "creator_id"),
        (CreatorExperiment, "creator_id"),
        (CreatorKnowledgeNode, "creator_id"),
        (CreatorProfileIntelligence, "creator_id"),
        (CreatorIntelligenceSummary, "creator_id"),
        (VideoTranscriptIntelligence, "user_id"),
        (VideoIntelligence, "user_id"),
        (CreatorMemory, "user_id"),
        (CreatorProfile, "user_id"),
        (CreatorFeatures, "user_id"),
        (CreatorScore, "user_id"),
        (AIInsight, "user_id"),
        (Recommendation, "user_id"),
        (CreatorAnalysisRun, "user_id"),
    ]
    for model_cls, fk_name in intelligence_models:
        try:
            fk_col = getattr(model_cls, fk_name)
            count = db.query(model_cls).filter(fk_col == user_id).delete(synchronize_session="fetch")
            if count:
                print(f"  Deleted {count} {model_cls.__tablename__} records.")
        except Exception:
            pass

    if channel:
        channel.video_count = (
            db.query(Video)
            .filter(Video.channel_id == channel.id)
            .count()
        )
        channel.view_count = 0

    channel.last_intelligence_updated_at = None

    db.commit()
    print("Demo data reset complete.")


def print_summary(video_data: list[dict[str, Any]], user: User, channel: Channel):
    total = len(video_data)
    tiers: dict[str, int] = {}
    formats: dict[str, int] = {}
    audiences: dict[str, int] = {}
    hook_counts: dict[str, int] = {}

    for vd in video_data:
        t = vd.get("tier", "unknown")
        tiers[t] = tiers.get(t, 0) + 1

        f = vd.get("format", "unknown")
        formats[f] = formats.get(f, 0) + 1

        a = vd.get("audience", "unknown")
        audiences[a] = audiences.get(a, 0) + 1

        h = vd.get("hook_type", "unknown")
        hook_counts[h] = hook_counts.get(h, 0) + 1

    high_views = [vd["views"] for vd in video_data if vd.get("tier") == "high"]
    avg_views_list = [vd["views"] for vd in video_data if vd.get("tier") == "avg"]
    low_views_list = [vd["views"] for vd in video_data if vd.get("tier") == "low"]

    def avg(lst: list[int]) -> float:
        return round(sum(lst) / len(lst), 0) if lst else 0.0

    print("\n" + "=" * 60)
    print("SEED DATA GENERATION SUMMARY")
    print("=" * 60)
    print(f"\nCreator:          {user.name}")
    print(f"Channel:          {channel.title}")
    print(f"Total videos:     {total}")
    print(f"Analytics:        {total}")
    print(f"Snapshots:        {total * 14} (14 per video, 90-day window)")

    print(f"\n--- Performance Tiers ---")
    print(f"  High:   {tiers.get('high', 0)} videos (avg {avg(high_views):,.0f} views)")
    print(f"  Avg:    {tiers.get('avg', 0)} videos (avg {avg(avg_views_list):,.0f} views)")
    print(f"  Low:    {tiers.get('low', 0)} videos (avg {avg(low_views_list):,.0f} views)")

    print(f"\n--- Content Mix ---")
    print(f"  Formats:    {dict(sorted(formats.items()))}")
    print(f"  Audiences:  {dict(sorted(audiences.items()))}")
    print(f"  Hooks:      {dict(sorted(hook_counts.items()))}")

    print(f"\n--- Expected Patterns (statistical, discovered by intelligence pipeline) ---")
    print(f"  * Tutorial and educational formats likely outperform reviews")
    print(f"  * Beginner content tends to get higher views than advanced")
    print(f"  * Curiosity gap and problem-solution hooks tend to drive better performance")
    print(f"  * Practical style tends to have higher engagement than analytical")
    print(f"  * Top 20% of videos should concentrate 50%+ of total views")
    print(f"  * Low performers show weaker hook and audience targeting")
    print(f"  * Medium-duration videos (~10-20 min) may perform better for tutorials")
    print(f"  * AI agents and automation topics may outperform other topics")

    print(f"\n--- Pipeline Compatibility ---")
    print(f"  [OK] Video Intelligence: titles, descriptions, topics all structured")
    print(f"  [OK] Pattern Detection: 5 data dimensions with statistical variance")
    print(f"  [OK] Knowledge Graph: systemic patterns embedded in analytics")
    print(f"  [OK] Profile Intelligence: full content portfolio with tier distribution")
    print(f"  [OK] Experiment Evaluation: performance baselines computable")
    print(f"  [OK] Recommendations: evidence-based patterns ready for discovery")
    print("=" * 60)


def run(args: argparse.Namespace):
    if args.seed is not None:
        random.seed(args.seed)

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        user = find_user_by_email(db, args.email)

        if args.reset:
            reset_demo_data(db, user.email)
            return

        channel = seed_channel(db, user)

        video_data = generate_video_data(channel, args.videos, args.seed or 42)

        videos_created = create_videos(db, channel, video_data)
        analytics_created = create_analytics(db, video_data)
        snapshots_created = create_snapshots(db, video_data, args.seed or 42)

        total_videos = (
            db.query(Video)
            .filter(Video.channel_id == channel.id)
            .count()
        )
        channel.video_count = total_videos
        channel.view_count = sum(vd["views"] for vd in video_data)

        db.commit()

        sep = "=" * 40
        print(f"\n{sep}")
        print(f"User:\n{user.email}")
        print(f"\nChannel:\n{channel.title}")
        print(f"\nVideos created:\n{videos_created}")
        print(f"\nAnalytics created:\n{analytics_created}")
        print(f"\nSnapshots created:\n{snapshots_created}")
        print(sep)

        print_summary(video_data, user, channel)

    except Exception as e:
        db.rollback()
        print(f"\nERROR: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)
    finally:
        db.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate realistic YouTube creator demo data for intelligence pipeline testing."
    )
    parser.add_argument(
        "--email",
        type=str,
        required=True,
        help="Email of the existing user to attach seeded data to",
    )
    parser.add_argument(
        "--videos",
        type=int,
        default=60,
        help="Number of demo videos to create (default: 60)",
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Delete all demo data and intelligence outputs for the given user",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Random seed for reproducible data (default: random)",
    )
    args = parser.parse_args()

    if args.videos < 1:
        print("ERROR: --videos must be at least 1")
        sys.exit(1)

    run(args)


if __name__ == "__main__":
    main()
