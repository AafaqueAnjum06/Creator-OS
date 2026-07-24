"""
Creator OS Intelligence Health Check.

Usage:
    python scripts/intelligence_health_check.py --email user@example.com
    python scripts/intelligence_health_check.py --email user@example.com --verbose

Output:
    Creator Intelligence Report with full pipeline health assessment.
"""

import argparse
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy.orm import Session
from sqlalchemy import func

from app.core.database import SessionLocal
from app.models.user import User
from app.models.video import Video
from app.models.channel import Channel
from app.models.video_intelligence import VideoIntelligence
from app.models.video_transcript_intelligence import VideoTranscriptIntelligence
from app.models.creator_knowledge_node import CreatorKnowledgeNode
from app.models.creator_profile_intelligence import CreatorProfileIntelligence
from app.models.creator_intelligence_summary import CreatorIntelligenceSummary
from app.models.creator_memory import CreatorMemory
from app.models.creator_recommendation import CreatorRecommendation


def get_user(db, email: str) -> User | None:
    return db.query(User).filter(User.email == email).first()


def get_channel(db, user_id: int) -> Channel | None:
    return db.query(Channel).filter(Channel.user_id == user_id).first()


def build_report(db, user: User, verbose: bool = False) -> dict:
    user_id = user.id
    channel = get_channel(db, user_id)
    now = datetime.now(timezone.utc).replace(tzinfo=None)

    report = {
        "user_email": user.email,
        "user_name": user.name,
        "user_id": user_id,
        "timestamp": now.isoformat(),
        "videos": {"total": 0, "with_intelligence": 0, "with_transcript_intelligence": 0, "missing_intelligence": 0},
        "extraction": {},
        "knowledge": {"total": 0, "winning": 0, "losing": 0, "audience_insight": 0, "content_strategy": 0, "structure_insight": 0},
        "profile": {"exists": False, "confidence": None, "knowledge_count": None, "has_winning_patterns": False, "has_losing_patterns": False, "last_updated": None},
        "summary": {"exists": False, "confidence": None, "generated_at": None, "length": 0, "version": None},
        "memory": {"total": 0, "by_type": {}, "by_source": {}, "duplicates_prevented": 0, "importance_range": [0.0, 0.0]},
        "recommendations": {"total": 0, "by_status": {}, "by_type": {}, "avg_confidence": 0.0},
        "confidence_chain": {},
        "warnings": [],
        "details": {},
    }

    total_videos = db.query(Video).filter(Video.channel_id == channel.id).count() if channel else 0
    report["videos"]["total"] = total_videos

    vi_count = db.query(VideoIntelligence).filter(VideoIntelligence.user_id == user_id).count()
    report["videos"]["with_intelligence"] = vi_count
    report["videos"]["missing_intelligence"] = max(0, total_videos - vi_count)
    report["videos"]["with_transcript_intelligence"] = db.query(VideoTranscriptIntelligence).filter(
        VideoTranscriptIntelligence.user_id == user_id,
    ).count()

    vi_records = db.query(VideoIntelligence).filter(VideoIntelligence.user_id == user_id).all()
    content_formats = defaultdict(int)
    difficulty_levels = defaultdict(int)
    hook_types = defaultdict(int)
    styles = defaultdict(int)
    performance_contexts = defaultdict(int)
    for vi in vi_records:
        if vi.content_format:
            content_formats[vi.content_format] += 1
        if vi.difficulty_level:
            difficulty_levels[vi.difficulty_level] += 1
        if vi.hook_type:
            hook_types[vi.hook_type] += 1
        if vi.style:
            styles[vi.style] += 1
        if vi.performance_context:
            performance_contexts[vi.performance_context] += 1

    report["extraction"] = {
        "video_intelligence": {"count": vi_count, "total": total_videos},
        "transcript_intelligence": {"count": report["videos"]["with_transcript_intelligence"], "total": total_videos},
        "content_formats": dict(content_formats),
        "difficulty_levels": dict(difficulty_levels),
        "hook_types": dict(hook_types),
        "styles": dict(styles),
        "performance_contexts": dict(performance_contexts),
    }

    nodes = db.query(CreatorKnowledgeNode).filter(
        CreatorKnowledgeNode.creator_id == user_id,
    ).all()
    report["knowledge"]["total"] = len(nodes)
    node_confidences = []
    for n in nodes:
        node_confidences.append(n.confidence_score)
        if n.knowledge_type == "winning_pattern":
            report["knowledge"]["winning"] += 1
        elif n.knowledge_type == "losing_pattern":
            report["knowledge"]["losing"] += 1
        elif n.knowledge_type == "audience_insight":
            report["knowledge"]["audience_insight"] += 1
        elif n.knowledge_type == "content_strategy":
            report["knowledge"]["content_strategy"] += 1
        elif n.knowledge_type == "structure_insight":
            report["knowledge"]["structure_insight"] += 1

    if node_confidences:
        report["knowledge"]["avg_confidence"] = round(sum(node_confidences) / len(node_confidences), 4)
        report["knowledge"]["max_confidence"] = round(max(node_confidences), 4)
        report["knowledge"]["min_confidence"] = round(min(node_confidences), 4)

    if verbose:
        report["details"]["knowledge_nodes"] = []
        for n in sorted(nodes, key=lambda x: x.confidence_score, reverse=True)[:20]:
            report["details"]["knowledge_nodes"].append({
                "id": n.id,
                "type": n.knowledge_type,
                "claim": n.claim[:100],
                "confidence": n.confidence_score,
                "evidence": n.evidence_count,
                "impact": round(n.impact_score, 4),
                "conditions": n.conditions,
            })

    profile = db.query(CreatorProfileIntelligence).filter(
        CreatorProfileIntelligence.creator_id == user_id,
    ).first()
    if profile:
        report["profile"]["exists"] = True
        report["profile"]["confidence"] = round(profile.confidence_score, 4)
        report["profile"]["knowledge_count"] = profile.knowledge_count
        report["profile"]["last_updated"] = str(profile.last_updated_at) if profile.last_updated_at else None

        pd = profile.profile_data or {}
        winning = pd.get("winning_patterns", [])
        losing = pd.get("losing_patterns", [])
        report["profile"]["has_winning_patterns"] = len(winning) > 0
        report["profile"]["has_losing_patterns"] = len(losing) > 0

        if verbose:
            report["details"]["winning_patterns"] = winning[:5] if winning else []
            report["details"]["losing_patterns"] = losing[:3] if losing else []
            report["details"]["profile_strengths"] = pd.get("strengths", [])
            report["details"]["profile_weaknesses"] = pd.get("weaknesses", [])
            report["details"]["profile_audience"] = pd.get("audience", {})
            report["details"]["profile_content_identity"] = pd.get("content_identity", {})
    else:
        report["warnings"].append("Profile not generated")

    summary = db.query(CreatorIntelligenceSummary).filter(
        CreatorIntelligenceSummary.creator_id == user_id,
    ).first()
    if summary:
        report["summary"]["exists"] = True
        report["summary"]["confidence"] = round(summary.confidence_score, 4)
        report["summary"]["generated_at"] = str(summary.generated_at) if summary.generated_at else None
        report["summary"]["length"] = len(summary.summary_text) if summary.summary_text else 0
        report["summary"]["version"] = summary.summary_version
        if verbose:
            report["details"]["summary_text"] = summary.summary_text
    else:
        report["warnings"].append("Intelligence summary not generated")

    memories = db.query(CreatorMemory).filter(
        CreatorMemory.user_id == user_id,
    ).order_by(CreatorMemory.created_at.desc()).all()
    report["memory"]["total"] = len(memories)
    if memories:
        importances = [m.importance_score for m in memories]
        report["memory"]["importance_range"] = [round(min(importances), 4), round(max(importances), 4)]
    memory_by_type = defaultdict(int)
    memory_by_source = defaultdict(int)
    for m in memories:
        memory_by_type[m.memory_type] += 1
        memory_by_source[m.source or "unknown"] += 1
    report["memory"]["by_type"] = dict(memory_by_type)
    report["memory"]["by_source"] = dict(memory_by_source)

    duplicate_count = db.query(CreatorMemory).filter(
        CreatorMemory.user_id == user_id,
    ).count() - len(set(
        (m.title, m.memory_type) for m in memories
    ))
    report["memory"]["duplicates_prevented"] = max(0, duplicate_count)

    if verbose:
        report["details"]["memories"] = []
        for m in memories[:20]:
            report["details"]["memories"].append({
                "id": m.id,
                "type": m.memory_type,
                "source": m.source,
                "importance": m.importance_score,
                "title": m.title[:80],
            })

    recommendations = db.query(CreatorRecommendation).filter(
        CreatorRecommendation.creator_id == user_id,
    ).all()
    report["recommendations"]["total"] = len(recommendations)
    rec_by_status = defaultdict(int)
    rec_by_type = defaultdict(int)
    rec_confidences = []
    for r in recommendations:
        rec_by_status[r.status] += 1
        rec_by_type[r.recommendation_type] += 1
        rec_confidences.append(r.confidence_score)
    report["recommendations"]["by_status"] = dict(rec_by_status)
    report["recommendations"]["by_type"] = dict(rec_by_type)
    if rec_confidences:
        report["recommendations"]["avg_confidence"] = round(sum(rec_confidences) / len(rec_confidences), 4)

    if verbose and recommendations:
        report["details"]["recommendations"] = []
        for r in sorted(recommendations, key=lambda x: x.confidence_score, reverse=True)[:10]:
            report["details"]["recommendations"].append({
                "id": r.id,
                "type": r.recommendation_type,
                "status": r.status,
                "title": r.title[:100],
                "confidence": r.confidence_score,
            })

    max_knowledge_confidence = report["knowledge"].get("max_confidence", 0) if report["knowledge"]["total"] > 0 else 0
    profile_confidence = report["profile"]["confidence"] or 0
    summary_confidence = report["summary"]["confidence"] or 0
    max_memory_importance = report["memory"]["importance_range"][1] if report["memory"]["total"] > 0 else 0

    report["confidence_chain"] = {
        "knowledge_max": max_knowledge_confidence,
        "profile": profile_confidence,
        "summary": summary_confidence,
        "memory_max": max_memory_importance,
        "chain_ok": (
            (max_knowledge_confidence >= profile_confidence if max_knowledge_confidence > 0 else True) and
            (profile_confidence >= summary_confidence if profile_confidence > 0 else True) and
            (summary_confidence >= max_memory_importance if summary_confidence > 0 else True)
        ),
    }

    if report["profile"]["exists"] and max_knowledge_confidence > 0 and profile_confidence > max_knowledge_confidence:
        report["warnings"].append("Profile confidence exceeds knowledge max confidence")
    if report["summary"]["exists"] and profile_confidence > 0 and summary_confidence > profile_confidence:
        report["warnings"].append("Summary confidence exceeds profile confidence")
    if report["memory"]["total"] > 0 and summary_confidence > 0 and max_memory_importance > summary_confidence:
        report["warnings"].append("Memory importance exceeds summary confidence")
    if report["profile"]["exists"] and not report["profile"]["has_winning_patterns"]:
        report["warnings"].append("Profile has no winning patterns")
    if report["knowledge"]["total"] > 0 and report["knowledge"]["winning"] == 0:
        report["warnings"].append("Knowledge has no winning patterns")
    if report["knowledge"]["total"] > 0 and report["knowledge"]["losing"] == 0:
        report["warnings"].append("Knowledge has no losing patterns")

    if report["profile"]["exists"] and profile_confidence < 0.3:
        report["warnings"].append("Low profile confidence (< 30%)")
    if report["summary"]["exists"] and summary_confidence < 0.3:
        report["warnings"].append("Low summary confidence (< 30%)")

    vi_avg_conf = 0.0
    if vi_records:
        vi_avg_conf = round(sum(r.confidence_score for r in vi_records) / len(vi_records), 4)
        if vi_avg_conf < 0.3:
            report["warnings"].append(f"Low average video intelligence confidence ({vi_avg_conf})")

    report["extraction"]["avg_vi_confidence"] = vi_avg_conf

    return report


def print_report(report: dict):
    sep = "=" * 60
    dashes = "-" * 60

    print()
    print(sep)
    print(f"  CREATOR INTELLIGENCE REPORT")
    print(sep)

    print(f"\n  Creator:    {report['user_name']}")
    print(f"  Email:      {report['user_email']}")
    print(f"  Report at:  {report['timestamp']}")
    print()

    v = report["videos"]
    print(f"  {'Videos':.<35} {v['total']}")
    print(dashes)

    print(f"\n  EXTRACTION")
    print(dashes)
    vi = report["extraction"]["video_intelligence"]
    ti = report["extraction"]["transcript_intelligence"]
    vi_pct = f"{vi['count']}/{vi['total']}"
    ti_pct = f"{ti['count']}/{ti['total']}"
    print(f"  {'Video Intelligence':.<35} {vi_pct}")
    print(f"  {'Transcript Intelligence':.<35} {ti_pct}")
    if v['missing_intelligence'] > 0:
        print(f"  {'  WARNING: missing':.<35} {v['missing_intelligence']} videos")

    vi_avg = report["extraction"].get("avg_vi_confidence", 0)
    if vi_avg > 0:
        print(f"  {'Avg VI confidence':.<35} {vi_avg:.0%}")

    print(f"\n  Content Mix:")
    for fmt, count in sorted(report["extraction"]["content_formats"].items()):
        print(f"    {fmt:.<30} {count}")
    for aud, count in sorted(report["extraction"]["difficulty_levels"].items()):
        print(f"    {aud} difficulty: {count}")
    for pc, count in sorted(report["extraction"]["performance_contexts"].items()):
        print(f"    performance={pc}: {count}")

    print(f"\n  KNOWLEDGE GRAPH")
    print(dashes)
    k = report["knowledge"]
    print(f"  {'Total nodes':.<35} {k['total']}")
    print(f"  {'Winning patterns':.<35} {k['winning']}")
    print(f"  {'Losing patterns':.<35} {k['losing']}")
    print(f"  {'Audience insights':.<35} {k['audience_insight']}")
    print(f"  {'Content strategies':.<35} {k['content_strategy']}")
    print(f"  {'Structure insights':.<35} {k['structure_insight']}")
    if k.get("avg_confidence"):
        print(f"  {'Avg confidence':.<35} {k['avg_confidence']:.0%}")
        print(f"  {'Max confidence':.<35} {k['max_confidence']:.0%}")

    if report["details"].get("knowledge_nodes"):
        print(f"\n  Top Knowledge Nodes (by confidence):")
        for n in report["details"]["knowledge_nodes"][:10]:
            print(f"    [{n['type']:20s}] conf={n['confidence']:.2f} "
                  f"ev={n['evidence']} imp={n['impact']:.2f} | {n['claim']}")

    print(f"\n  PROFILE INTELLIGENCE")
    print(dashes)
    p = report["profile"]
    if p["exists"]:
        print(f"  {'Generated':.<35} yes")
        print(f"  {'Confidence':.<35} {p['confidence']:.0%}")
        print(f"  {'Knowledge count':.<35} {p['knowledge_count']}")
        print(f"  {'Winning patterns':.<35} {'yes' if p['has_winning_patterns'] else 'no'}")
        print(f"  {'Losing patterns':.<35} {'yes' if p['has_losing_patterns'] else 'no'}")
        if p["last_updated"]:
            print(f"  {'Last updated':.<35} {p['last_updated']}")

        if report["details"].get("profile_strengths"):
            print(f"  Strengths:")
            for s in report["details"]["profile_strengths"]:
                print(f"    - {s}")
        if report["details"].get("profile_weaknesses"):
            print(f"  Weaknesses:")
            for w in report["details"]["profile_weaknesses"]:
                print(f"    - {w}")
        if report["details"].get("profile_content_identity"):
            ci = report["details"]["profile_content_identity"]
            formats = ci.get("dominant_formats", [])
            styles = ci.get("dominant_styles", [])
            if formats:
                print(f"  Formats: {', '.join(formats)}")
            if styles:
                print(f"  Styles: {', '.join(styles)}")
    else:
        print(f"  {'Generated':.<35} NO")

    print(f"\n  INTELLIGENCE SUMMARY")
    print(dashes)
    s = report["summary"]
    if s["exists"]:
        print(f"  {'Generated':.<35} yes")
        print(f"  {'Confidence':.<35} {s['confidence']:.0%}")
        print(f"  {'Length':.<35} {s['length']} chars")
        print(f"  {'Version':.<35} {s['version']}")
        if s["generated_at"]:
            print(f"  {'Generated at':.<35} {s['generated_at']}")
        if report["details"].get("summary_text"):
            text = report["details"]["summary_text"]
            print(f"\n  Summary Preview:")
            for line in text.split(". ")[:4]:
                print(f"    {line.strip()}{'.' if not line.strip().endswith('.') else ''}")
    else:
        print(f"  {'Generated':.<35} NO")

    print(f"\n  MEMORIES")
    print(dashes)
    m = report["memory"]
    print(f"  {'Total':.<35} {m['total']}")
    print(f"  {'Importance range':.<35} {m['importance_range'][0]:.2f} - {m['importance_range'][1]:.2f}")
    print(f"  {'Duplicates prevented':.<35} ~{m['duplicates_prevented']}")
    if m["by_type"]:
        print(f"  By type:")
        for mt, count in sorted(m["by_type"].items()):
            print(f"    {mt:.<30} {count}")
    if m["by_source"]:
        print(f"  By source:")
        for src, count in sorted(m["by_source"].items()):
            print(f"    {src:.<30} {count}")

    print(f"\n  RECOMMENDATIONS")
    print(dashes)
    r = report["recommendations"]
    print(f"  {'Total':.<35} {r['total']}")
    if r.get("avg_confidence"):
        print(f"  {'Avg confidence':.<35} {r['avg_confidence']:.0%}")
    if r["by_status"]:
        print(f"  By status:")
        for st, count in sorted(r["by_status"].items()):
            print(f"    {st:.<30} {count}")
    if r["by_type"]:
        print(f"  By type:")
        for rt, count in sorted(r["by_type"].items()):
            print(f"    {rt:.<30} {count}")

    print(f"\n  CONFIDENCE CHAIN")
    print(dashes)
    c = report["confidence_chain"]
    print(f"  {'Knowledge (max)':.<35} {c['knowledge_max']:.2f}")
    print(f"  {'Profile':.<35} {c['profile']:.2f}")
    print(f"  {'Summary':.<35} {c['summary']:.2f}")
    print(f"  {'Memory (max)':.<35} {c['memory_max']:.2f}")
    chain_ok = c.get("chain_ok", False)
    print(f"  {'Chain valid':.<35} {'YES' if chain_ok else 'NO - confidence decreases downstream'}")

    print(f"\n  WARNINGS")
    print(dashes)
    warnings = report["warnings"]
    if warnings:
        for w in warnings:
            print(f"    !  {w}")
    else:
        print(f"    No warnings - all systems healthy")

    all_layers_present = (
        v["with_intelligence"] > 0
        and report["knowledge"]["total"] > 0
        and report["profile"]["exists"]
        and report["summary"]["exists"]
        and report["memory"]["total"] > 0
    )
    sep_line = "-" * 60
    print(f"\n  {sep_line}")
    if all_layers_present and not warnings:
        print(f"  STATUS: HEALTHY - All intelligence layers operational with no warnings")
    elif all_layers_present and warnings:
        print(f"  STATUS: DEGRADED - All layers present but {len(warnings)} warning(s)")
    else:
        missing = []
        if v["with_intelligence"] == 0:
            missing.append("Video Intelligence")
        if report["knowledge"]["total"] == 0:
            missing.append("Knowledge Graph")
        if not report["profile"]["exists"]:
            missing.append("Profile Intelligence")
        if not report["summary"]["exists"]:
            missing.append("Intelligence Summary")
        if report["memory"]["total"] == 0:
            missing.append("Creator Memory")
        report["warnings"].append(f"Missing layers: {', '.join(missing)}")
        print(f"  STATUS: INCOMPLETE - Missing: {', '.join(missing)}")
    print(f"  {sep_line}\n")


def main():
    parser = argparse.ArgumentParser(
        description="Creator OS Intelligence Health Check",
    )
    parser.add_argument(
        "--email", required=True,
        help="Email of the creator to inspect",
    )
    parser.add_argument(
        "--verbose", action="store_true",
        help="Show detailed records (knowledge nodes, memories, recommendations)",
    )
    args = parser.parse_args()

    db = SessionLocal()
    try:
        user = get_user(db, args.email)
        if not user:
            print(f"User not found: {args.email}")
            sys.exit(1)

        report = build_report(db, user, verbose=args.verbose)
        print_report(report)
        return report

    finally:
        db.close()


if __name__ == "__main__":
    main()
