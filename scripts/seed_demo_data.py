"""
Production-grade demo data generator.

Creates a fake but realistic YouTube creator account that behaves
exactly like a real synced user. Uses SQLAlchemy ORM only.

Usage:
    python scripts/seed_demo_data.py --email user@email.com --videos 50
    python scripts/seed_demo_data.py --email user@email.com --reset
    python scripts/seed_demo_data.py --email user@email.com --verify
"""

import argparse
import sys
import hashlib
from pathlib import Path
from datetime import datetime, timedelta, timezone
from random import randint, choice, uniform, random, shuffle

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.database import SessionLocal
from app.models.user import User
from app.models.channel import Channel
from app.models.video import Video
from app.models.video_analytics import VideoAnalytics
from app.models.video_analytics_snapshot import VideoAnalyticsSnapshot
from app.models.creator_features import CreatorFeatures
from app.models.creator_score import CreatorScore
from app.models.ai_insight import AIInsight
from app.models.recommendation import Recommendation
from app.models.creator_analysis_run import CreatorAnalysisRun


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

NOW = datetime.now(timezone.utc).replace(tzinfo=None)

CHANNEL_TITLES = [
    "AI Automation Pro",
    "The AI Lab",
    "Automation Academy",
    "Future Workflows",
    "Smart Systems",
]

CHANNEL_DESCRIPTIONS = [
    "Exploring AI automation tools, workflows, and best practices for modern creators.",
    "Deep dives into AI tools, prompt engineering, and productivity automation.",
    "Learn how to automate your workflow with cutting-edge AI technology.",
    "Practical tutorials on AI, machine learning, and business automation.",
    "Building smart systems with AI — tutorials, reviews, and insights.",
]

VIDEO_TITLES_VIRAL = [
    "I Automated My Entire Workflow With AI (You Can Too)",
    "This AI Tool Changed Everything — Full Tutorial",
    "How I Used AI to 10x My Productivity",
    "The Ultimate AI Automation Guide for 2026",
    "ChatGPT vs Claude vs Gemini — Which Is Best for Automation?",
    "AI Agents Are Here — Here's What They Can Do",
    "I Built a Fully Automated Business With AI (Step by Step)",
    "Top 10 AI Tools You NEED to Try in 2026",
    "How to Automate Your Entire Content Creation Pipeline",
    "The Future of AI Automation Is Already Here",
]

VIDEO_TITLES_NORMAL = [
    "How to Use AI for Email Automation",
    "Building a Custom GPT for Your Workflow",
    "AI Video Editing Tools Compared",
    "Automating Social Media Posts With AI",
    "Prompt Engineering Tips for Better Results",
    "How to Set Up AI-Powered Customer Support",
    "Using AI to Analyze Your YouTube Analytics",
    "AI Image Generation for Thumbnails",
    "Automating Data Entry With AI Tools",
    "How to Create AI Workflows With No Code",
    "AI Transcription Tools — Which One Is Best?",
    "Automating Research With AI Assistants",
    "Building AI Chatbots for Your Website",
    "AI Content Repurposing Strategy",
    "How to Use AI for Market Research",
    "AI Meeting Summarizer — Full Build Tutorial",
    "Automating Invoice Processing With AI",
    "AI Copywriting Tools Compared",
    "Setting Up AI Monitoring for Social Media",
    "How to Train AI on Your Own Data",
    "AI Workflow Automation for Small Businesses",
    "Using AI to Generate Video Scripts",
    "AI Tools for Project Management",
    "Automating Email Responses With AI",
    "How to Build an AI-Powered Dashboard",
]

VIDEO_TITLES_LOW = [
    "Quick Tip: AI Automation in 60 Seconds",
    "My First Attempt at AI Automation",
    "Simple AI Workflow for Beginners",
    "Testing a New AI Tool — First Impressions",
    "AI Automation Update — What I Learned",
    "Trying Out AI for Task Management",
    "Beginner's Guide to AI Prompts",
    "AI Tool Setup Walkthrough",
    "Quick Review: Latest AI Update",
    "Experimenting With AI Automation",
    "AI Automation — Week 1 Results",
    "Setting Up Your First AI Workflow",
    "AI for Personal Productivity",
    "Troubleshooting Common AI Issues",
    "Quick Comparison: AI Free vs Paid",
    "AI Automation Challenge — Day 1",
    "How I Use AI for Daily Tasks",
    "AI Tool I'm Testing This Week",
    "Simple Automation Idea You Can Try",
    "Weekend Project: AI Automation Script",
]

TOPICS = [
    "ChatGPT automation", "Claude workflows", "Gemini AI tools",
    "AI agents", "prompt engineering", "no-code automation",
    "content automation", "AI analytics", "workflow optimization",
    "AI productivity", "business automation", "AI tutorials",
    "tool reviews", "automation scripts", "AI integration",
]

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def dt_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def random_past(days_back: int) -> datetime:
    return dt_now() - timedelta(
        days=randint(0, days_back),
        hours=randint(0, 23),
        minutes=randint(0, 59),
    )



def pick_video_title(group: str) -> str:
    pool = {
        "viral": VIDEO_TITLES_VIRAL,
        "normal": VIDEO_TITLES_NORMAL,
        "low": VIDEO_TITLES_LOW,
    }
    return choice(pool[group])


def generate_description(title: str, index: int) -> str:
    return (
        f"In this video, we explore {title.lower()}. "
        f"Learn practical tips, real-world examples, "
        f"and step-by-step workflows you can apply today. "
        f"Part of our ongoing series on AI-powered automation. "
        f"#Video{index + 1}"
    )


# ---------------------------------------------------------------------------
# Seed logic
# ---------------------------------------------------------------------------

def seed_user(db, email: str) -> User:
    user = db.query(User).filter(User.email == email).first()
    if not user:
        print(f"Error: No user found with email '{email}'")
        print("Please log in via Google OAuth first to create an account.")
        sys.exit(1)
    return user


def seed_channel(db, user: User) -> Channel:
    channel = db.query(Channel).filter(Channel.user_id == user.id).first()
    if channel:
        return channel

    channel = Channel(
        youtube_channel_id=f"demo_channel_{user.id}",
        title=CHANNEL_TITLES[user.id % len(CHANNEL_TITLES)],
        description=CHANNEL_DESCRIPTIONS[user.id % len(CHANNEL_DESCRIPTIONS)],
        thumbnail_url=(
            f"https://i.ytimg.com/vi/demo_channel_{user.id}/hqdefault.jpg"
        ),
        subscriber_count=25000,
        video_count=0,
        view_count=1000000,
        last_synced_at=dt_now(),
        user_id=user.id,
    )
    db.add(channel)
    db.flush()
    return channel


def _make_youtube_video_id(channel_id: int, index: int) -> str:
    raw = f"demo_v2_{channel_id}_{index}"
    h = hashlib.md5(raw.encode()).hexdigest()[:11]
    return f"demo_{h}"


def seed_videos(db, channel: Channel, count: int) -> list:
    existing = (
        db.query(Video)
        .filter(
            Video.channel_id == channel.id,
            Video.youtube_video_id.like("demo_%"),
        )
        .order_by(Video.id)
        .all()
    )

    if len(existing) >= count:
        groups = ["viral", "normal", "low"]
        assigned = []
        for video in existing[:count]:
            sort_key = hash(video.youtube_video_id)
            group = groups[sort_key % len(groups)]
            final_views = video.analytics.views if video.analytics else randint(5000, 50000)
            assigned.append((video, group, final_views))
        return assigned, 0

    assigned = []
    for video in existing:
        group = "normal"
        final_views = video.analytics.views if video.analytics else randint(5000, 50000)
        assigned.append((video, group, final_views))

    remaining = count - len(existing)
    viral_count = max(1, remaining // 10)
    normal_count = remaining // 2
    low_count = remaining - viral_count - normal_count

    groups = (
        ["viral"] * viral_count
        + ["normal"] * normal_count
        + ["low"] * low_count
    )
    shuffle(groups)

    start_date = dt_now() - timedelta(days=count * 7)
    offset = len(existing)

    for i in range(remaining):
        group = groups[i]
        published_at = start_date + timedelta(
            days=(offset + i) * 7, hours=randint(8, 18)
        )

        if group == "viral":
            final_views = randint(100000, 1000000)
            duration = randint(480, 2400)
        elif group == "normal":
            final_views = randint(5000, 50000)
            duration = randint(300, 1800)
        else:
            final_views = randint(100, 5000)
            duration = randint(60, 600)

        video_id_str = _make_youtube_video_id(channel.id, offset + i)
        title = pick_video_title(group)

        video = Video(
            youtube_video_id=video_id_str,
            title=title,
            description=generate_description(title, offset + i),
            duration=duration,
            published_at=published_at,
            thumbnail_url=(
                f"https://i.ytimg.com/vi/{video_id_str}/hqdefault.jpg"
            ),
            is_active=True,
            channel_id=channel.id,
        )
        db.add(video)
        db.flush()

        assigned.append((video, group, final_views))

    created_new = max(0, remaining)
    return assigned, created_new


def seed_analytics(db, video_data: list) -> int:
    created = 0
    video_ids = [v.id for v, _, _ in video_data]
    existing_ids = set(
        row[0] for row in
        db.query(VideoAnalytics.video_id)
        .filter(VideoAnalytics.video_id.in_(video_ids))
        .all()
    )

    for video, group, final_views in video_data:
        if video.id in existing_ids:
            continue

        likes = int(final_views * uniform(0.05, 0.15))
        comments = int(final_views * uniform(0.01, 0.05))

        analytics = VideoAnalytics(
            video_id=video.id,
            views=final_views,
            likes=likes,
            comments=comments,
        )
        db.add(analytics)
        created += 1

    return created


def seed_snapshots(db, video_data: list) -> tuple:
    new_total = 0
    existing_total = 0
    now = dt_now()

    for video, group, final_views in video_data:
        existing_snap_count = (
            db.query(VideoAnalyticsSnapshot)
            .filter(VideoAnalyticsSnapshot.video_id == video.id)
            .count()
        )
        if existing_snap_count > 0:
            existing_total += existing_snap_count
            continue

        likes = int(final_views * uniform(0.05, 0.15))
        comments = int(final_views * uniform(0.01, 0.05))

        days_back = 90
        interval = 7
        num_snapshots = days_back // interval + 1

        for snap_idx in range(num_snapshots):
            progress = snap_idx / (num_snapshots - 1) if num_snapshots > 1 else 1.0
            start_ratio = uniform(0.08, 0.20)

            view_ratio = start_ratio + (1.0 - start_ratio) * progress
            noise = uniform(0.90, 1.10)
            snap_views = max(1, int(final_views * view_ratio * noise))
            snap_likes = max(0, int(likes * view_ratio * noise))
            snap_comments = max(0, int(comments * view_ratio * noise))

            fetched_at = now - timedelta(
                days=days_back - snap_idx * interval,
                hours=randint(0, 6),
            )

            snapshot = VideoAnalyticsSnapshot(
                video_id=video.id,
                views=snap_views,
                likes=snap_likes,
                comments=snap_comments,
                fetched_at=fetched_at,
            )
            db.add(snapshot)
            new_total += 1

    return new_total, existing_total + new_total


def seed_creator_features(db, user: User, channel: Channel, video_data: list) -> bool:
    existing = db.query(CreatorFeatures).filter(
        CreatorFeatures.user_id == user.id
    ).first()
    if existing:
        return False

    all_views = sorted([fv for _, _, fv in video_data])
    avg_views = int(sum(all_views) / len(all_views)) if all_views else 0
    median_views = all_views[len(all_views) // 2] if all_views else 0

    features = CreatorFeatures(
        user_id=user.id,
        niche="AI Automation",
        content_style="Educational",
        avg_views=avg_views,
        median_views=median_views,
        avg_retention=round(uniform(55.0, 75.0), 1),
        avg_ctr=round(uniform(4.0, 12.0), 1),
        avg_video_duration=600,
        growth_pattern="Steady Growth",
        best_topics=["AI tutorials", "automation workflows", "tool comparisons"],
        worst_topics=["hardware reviews", "industry news", "live coding"],
        best_upload_days=["Tuesday", "Thursday", "Saturday"],
        best_upload_time="14:00 UTC",
        audience_behavior={
            "peak_hours": ["14-16", "20-22"],
            "device_split": {"mobile": 65, "desktop": 30, "tablet": 5},
            "age_groups": {"18-24": 30, "25-34": 45, "35-44": 20, "45+": 5},
            "top_countries": ["United States", "India", "United Kingdom",
                              "Canada", "Germany"],
        },
        last_analysis_hash=None,
        updated_at=dt_now(),
    )
    db.add(features)
    return True


def seed_creator_score(db, user: User) -> bool:
    existing = db.query(CreatorScore).filter(
        CreatorScore.user_id == user.id
    ).first()
    if existing:
        return False

    score = CreatorScore(
        user_id=user.id,
        score=round(uniform(65.0, 92.0), 1),
        consistency_score=round(uniform(60.0, 90.0), 1),
        topic_score=round(uniform(70.0, 95.0), 1),
        growth_score=round(uniform(55.0, 85.0), 1),
        engagement_score=round(uniform(60.0, 88.0), 1),
        performance_score=round(uniform(60.0, 90.0), 1),
        content_intelligence_score=round(uniform(60.0, 90.0), 1),
    )
    db.add(score)
    return True


def seed_insights(db, user: User) -> int:
    existing_count = db.query(AIInsight).filter(
        AIInsight.user_id == user.id
    ).count()
    if existing_count > 0:
        return 0

    insights_data = [
        {
            "title": "Your AI Tutorials Outperform Other Content",
            "description": (
                "AI tutorial videos consistently achieve 40% higher "
                "engagement than your other content types. Double down "
                "on step-by-step tutorials to maximize growth."
            ),
            "type": "content_performance",
            "priority": "high",
            "confidence": 0.88,
            "source": "deterministic",
            "metadata_json": {
                "metric": "engagement_rate",
                "comparison": "other_content",
                "uplift": 0.40
            },
        },
        {
            "title": "Audience Growth Accelerating on Tuesdays",
            "description": (
                "Your Tuesday uploads generate 35% more new subscribers "
                "compared to other weekdays. Consider scheduling your "
                "most important content for Tuesday mornings."
            ),
            "type": "audience",
            "priority": "high",
            "confidence": 0.82,
            "source": "deterministic",
            "metadata_json": {
                "day": "Tuesday",
                "subscriber_uplift": 0.35
            },
        },
        {
            "title": "Video Retention Drops After 8 Minutes",
            "description": (
                "Average retention declines sharply after the 8-minute "
                "mark. Consider keeping tutorial content concise and "
                "under 8 minutes for maximum watch time."
            ),
            "type": "retention",
            "priority": "medium",
            "confidence": 0.75,
            "source": "deterministic",
            "metadata_json": {
                "drop_off_point": "8min",
                "retention_before": 0.72,
                "retention_after": 0.38
            },
        },
        {
            "title": "AI Tool Reviews Generate High Click-Through Rates",
            "description": (
                "Videos comparing or reviewing AI tools achieve CTRs "
                "of 12-15%, significantly above your channel average "
                "of 7%. Thumbnails with tool logos perform best."
            ),
            "type": "engagement",
            "priority": "medium",
            "confidence": 0.79,
            "source": "deterministic",
            "metadata_json": {
                "ctr": 0.14,
                "channel_avg_ctr": 0.07
            },
        },
        {
            "title": "Steady Growth Trajectory in AI Automation Niche",
            "description": (
                "Your channel is growing at 15% month-over-month in "
                "the AI automation niche. At current trajectory, you "
                "will reach 50K subscribers in the next 6 months."
            ),
            "type": "growth",
            "priority": "high",
            "confidence": 0.85,
            "source": "deterministic",
            "metadata_json": {
                "monthly_growth_rate": 0.15,
                "projected_subs_6mo": 50000
            },
        },
        {
            "title": "Weekend Uploads Underperform by 25%",
            "description": (
                "Videos uploaded on weekends receive 25% fewer views "
                "in the first 48 hours. Shift weekend uploads to "
                "weekday morning slots for better performance."
            ),
            "type": "timing",
            "priority": "medium",
            "confidence": 0.72,
            "source": "deterministic",
            "metadata_json": {
                "weekend_penalty": 0.25,
                "recommended_day": "Tuesday"
            },
        },
        {
            "title": "Strong Correlation Between Title Keywords and Views",
            "description": (
                "Videos containing 'AI' and 'automation' in the title "
                "receive 2x more views on average. Continue using "
                "high-volume keywords in your titles."
            ),
            "type": "topic",
            "priority": "medium",
            "confidence": 0.81,
            "source": "deterministic",
            "metadata_json": {
                "keyword_uplift": 2.0,
                "top_keywords": ["AI", "automation", "workflow"]
            },
        },
        {
            "title": "Your Comment Engagement Rate Is Above Average",
            "description": (
                "Your channel maintains a 4.5% comment rate, well "
                "above the platform average of 2.3%. This signals a "
                "highly engaged community — encourage discussions "
                "with end-of-video questions."
            ),
            "type": "engagement",
            "priority": "low",
            "confidence": 0.68,
            "source": "deterministic",
            "metadata_json": {
                "comment_rate": 0.045,
                "platform_avg": 0.023
            },
        },
    ]

    for data in insights_data:
        insight = AIInsight(
            user_id=user.id,
            **data,
        )
        db.add(insight)

    return len(insights_data)


def seed_recommendations(db, user: User) -> int:
    existing_count = db.query(Recommendation).filter(
        Recommendation.user_id == user.id
    ).count()
    if existing_count > 0:
        return 0

    recommendations_data = [
        {
            "recommendation_type": "content_strategy",
            "content": (
                "Create more AI automation tutorials with step-by-step "
                "walkthroughs. Your audience responds best to practical, "
                "actionable content they can apply immediately."
            ),
            "confidence": 0.91,
        },
        {
            "recommendation_type": "posting_schedule",
            "content": (
                "Schedule your most important uploads for Tuesday or "
                "Thursday mornings at 14:00 UTC for maximum reach "
                "and engagement."
            ),
            "confidence": 0.85,
        },
        {
            "recommendation_type": "topic_focus",
            "content": (
                "Focus on AI tool comparisons and workflow automation "
                "tutorials. These topics generate the highest CTR "
                "and subscriber conversion rates."
            ),
            "confidence": 0.88,
        },
        {
            "recommendation_type": "engagement",
            "content": (
                "Add end-of-video discussion prompts to leverage your "
                "above-average comment rate. Ask viewers about their "
                "own automation workflows."
            ),
            "confidence": 0.76,
        },
        {
            "recommendation_type": "production",
            "content": (
                "Keep tutorial videos under 8 minutes to maintain "
                "retention. Consider splitting longer topics into "
                "multi-part series."
            ),
            "confidence": 0.82,
        },
        {
            "recommendation_type": "collaboration",
            "content": (
                "Collaborate with other AI automation creators to "
                "cross-pollinate audiences and accelerate subscriber "
                "growth."
            ),
            "confidence": 0.70,
        },
    ]

    for data in recommendations_data:
        rec = Recommendation(
            user_id=user.id,
            **data,
        )
        db.add(rec)

    return len(recommendations_data)


def seed_analysis_runs(db, user: User, num_videos: int) -> int:
    existing_count = db.query(CreatorAnalysisRun).filter(
        CreatorAnalysisRun.user_id == user.id
    ).count()
    if existing_count > 0:
        return 0

    runs_data = [
        {
            "analysis_type": "full",
            "provider": "google-gemini",
            "model": "gemini-2.0-flash",
            "videos_analyzed": num_videos,
            "insights_count": 8,
            "recommendations_count": 6,
            "summary": (
                f"Full creator analysis completed for "
                f"{num_videos} videos. Generated 8 insights "
                f"and 6 recommendations covering content "
                f"performance, audience growth, engagement "
                f"patterns, and optimization opportunities."
            ),
            "created_at": dt_now() - timedelta(days=2),
        },
        {
            "analysis_type": "full",
            "provider": "google-gemini",
            "model": "gemini-2.0-flash",
            "videos_analyzed": max(1, num_videos - 10),
            "insights_count": 6,
            "recommendations_count": 4,
            "summary": (
                f"Incremental analysis of recent content. "
                f"Detected improving trend in audience retention."
            ),
            "created_at": dt_now() - timedelta(days=9),
        },
        {
            "analysis_type": "full",
            "provider": "google-gemini",
            "model": "gemini-2.0-flash",
            "videos_analyzed": max(1, num_videos - 20),
            "insights_count": 5,
            "recommendations_count": 4,
            "summary": (
                f"Initial baseline analysis. Established "
                f"performance benchmarks for future comparisons."
            ),
            "created_at": dt_now() - timedelta(days=30),
        },
    ]

    for data in runs_data:
        run = CreatorAnalysisRun(
            user_id=user.id,
            **data,
        )
        db.add(run)

    return len(runs_data)


# ---------------------------------------------------------------------------
# Reset
# ---------------------------------------------------------------------------

def reset_demo_data(db, user: User) -> None:
    print(f"Resetting demo data for user {user.email}...")

    channel = db.query(Channel).filter(Channel.user_id == user.id).first()
    if not channel:
        print("  No channel found, nothing to reset")
        return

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

    db.query(CreatorFeatures).filter(
        CreatorFeatures.user_id == user.id
    ).delete(synchronize_session="fetch")

    db.query(CreatorScore).filter(
        CreatorScore.user_id == user.id
    ).delete(synchronize_session="fetch")

    db.query(AIInsight).filter(
        AIInsight.user_id == user.id
    ).delete(synchronize_session="fetch")

    db.query(Recommendation).filter(
        Recommendation.user_id == user.id
    ).delete(synchronize_session="fetch")

    db.query(CreatorAnalysisRun).filter(
        CreatorAnalysisRun.user_id == user.id
    ).delete(synchronize_session="fetch")

    channel.video_count = (
        db.query(Video)
        .filter(Video.channel_id == channel.id)
        .count()
    )

    db.commit()
    print(f"Demo data reset complete for {user.email}")


# ---------------------------------------------------------------------------
# Verify
# ---------------------------------------------------------------------------

def verify_data(db, user: User) -> bool:
    passed = True
    channel = db.query(Channel).filter(Channel.user_id == user.id).first()

    print(f"\nVerification report for {user.email}:\n")

    if not channel:
        print("  FAIL: No channel found")
        return False

    videos = (
        db.query(Video)
        .filter(Video.channel_id == channel.id)
        .all()
    )
    num_videos = len(videos)

    videos_without_analytics = 0
    videos_without_snapshots = 0
    for v in videos:
        if not v.analytics:
            videos_without_analytics += 1
        if not v.snapshots:
            videos_without_snapshots += 1

    if videos_without_analytics:
        print(f"  FAIL: {videos_without_analytics} videos without analytics")
        passed = False
    else:
        print(f"  OK: All {num_videos} videos have analytics")

    if videos_without_snapshots:
        print(f"  FAIL: {videos_without_snapshots} videos without snapshots")
        passed = False
    else:
        print(f"  OK: All {num_videos} videos have snapshots")

    actual_count = len(videos)
    if channel.video_count != actual_count:
        print(
            f"  FAIL: channel.video_count={channel.video_count} "
            f"!= actual videos={actual_count}"
        )
        passed = False
    else:
        print(f"  OK: channel.video_count ({channel.video_count}) matches actual")

    features = db.query(CreatorFeatures).filter(
        CreatorFeatures.user_id == user.id
    ).first()
    if features:
        print(f"  OK: Creator features exist (niche={features.niche})")
    else:
        print("  FAIL: Missing creator features")
        passed = False

    score = db.query(CreatorScore).filter(
        CreatorScore.user_id == user.id
    ).first()
    if score:
        print(f"  OK: Creator score exists (score={score.score})")
    else:
        print("  FAIL: Missing creator score")
        passed = False

    insight_count = db.query(AIInsight).filter(
        AIInsight.user_id == user.id
    ).count()
    if insight_count > 0:
        print(f"  OK: {insight_count} AI insights")
    else:
        print("  FAIL: No AI insights")
        passed = False

    rec_count = db.query(Recommendation).filter(
        Recommendation.user_id == user.id
    ).count()
    if rec_count > 0:
        print(f"  OK: {rec_count} recommendations")
    else:
        print("  FAIL: No recommendations")
        passed = False

    run_count = db.query(CreatorAnalysisRun).filter(
        CreatorAnalysisRun.user_id == user.id
    ).count()
    if run_count > 0:
        print(f"  OK: {run_count} analysis runs")
    else:
        print("  FAIL: No analysis runs")
        passed = False

    snap_count = (
        db.query(VideoAnalyticsSnapshot)
        .join(Video, VideoAnalyticsSnapshot.video_id == Video.id)
        .filter(Video.channel_id == channel.id)
        .count()
    )
    print(f"\n  Summary: {num_videos} videos, {snap_count} snapshots")

    if passed:
        print("\n  VERIFICATION PASSED")
    else:
        print("\n  VERIFICATION FAILED — see issues above")

    return passed


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def run(args):
    db = SessionLocal()
    try:
        user = seed_user(db, args.email)

        if args.reset:
            reset_demo_data(db, user)
            return

        if args.verify:
            verify_data(db, user)
            return

        channel = seed_channel(db, user)

        video_data, videos_created = seed_videos(
            db, channel, args.videos
        )
        analytics_created = seed_analytics(db, video_data)

        snap_new, snap_total = seed_snapshots(db, video_data)

        features_created = seed_creator_features(
            db, user, channel, video_data
        )
        score_created = seed_creator_score(db, user)
        insights_created = seed_insights(db, user)
        recs_created = seed_recommendations(db, user)
        runs_created = seed_analysis_runs(db, user, args.videos)

        total_videos = (
            db.query(Video)
            .filter(Video.channel_id == channel.id)
            .count()
        )
        channel.video_count = total_videos
        channel.view_count = sum(fv for _, _, fv in video_data)

        db.commit()

        print("\nSeed completed\n")
        print(f"User:  {user.email}")
        print(f"Channel:  {channel.title}")
        print(f"Total videos: {total_videos}\n")
        created_any = False
        if videos_created:
            print(f"  Created Videos:         {videos_created}")
            created_any = True
        if analytics_created:
            print(f"  Created Analytics:      {analytics_created}")
            created_any = True
        if snap_new:
            print(f"  Created Snapshots:      {snap_new} (total {snap_total})")
            created_any = True
        if features_created:
            print(f"  Created Creator Features")
            created_any = True
        if score_created:
            print(f"  Created Creator Score")
            created_any = True
        if insights_created:
            print(f"  Created Insights:       {insights_created}")
            created_any = True
        if recs_created:
            print(f"  Created Recommendations: {recs_created}")
            created_any = True
        if runs_created:
            print(f"  Created Analysis Runs:  {runs_created}")
            created_any = True
        if not created_any:
            print("  No new data created (already seeded)")

    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate demo YouTube creator data using SQLAlchemy models"
    )
    parser.add_argument(
        "--email",
        required=True,
        help="Email of existing user account",
    )
    parser.add_argument(
        "--videos",
        type=int,
        default=50,
        help="Number of demo videos to create (default: 50)",
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Delete all demo data for the given user",
    )
    parser.add_argument(
        "--verify",
        action="store_true",
        help="Check data integrity for the given user",
    )
    args = parser.parse_args()

    run(args)


if __name__ == "__main__":
    main()
