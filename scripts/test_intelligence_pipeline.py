"""
Creator OS Intelligence Pipeline Health Report.

Usage:
    python scripts/test_intelligence_pipeline.py --email user@example.com
    python scripts/test_intelligence_pipeline.py --email user@example.com --verbose

Output:
    Creator Intelligence Health Report with counts, confidence chain, and quality metrics.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.database import SessionLocal
from app.models.user import User
from app.models.video_intelligence import VideoIntelligence
from app.models.channel import Channel
from app.models.video import Video
from app.models.creator_knowledge_node import CreatorKnowledgeNode
from app.models.creator_profile_intelligence import CreatorProfileIntelligence
from app.models.creator_intelligence_summary import CreatorIntelligenceSummary
from app.models.creator_memory import CreatorMemory
from app.repositories.creator_memory_repository import CreatorMemoryRepository


def get_user(db, email: str) -> User | None:
    return db.query(User).filter(User.email == email).first()


def build_report(db, user: User, verbose: bool = False) -> dict:
    user_id = user.id

    total_videos = db.query(Video).join(Video.channel).filter(Channel.user_id == user_id).count()
    total_vi = db.query(VideoIntelligence).filter(VideoIntelligence.user_id == user_id).count()
    total_nodes = db.query(CreatorKnowledgeNode).filter(
        CreatorKnowledgeNode.creator_id == user_id,
    ).count()
    profile = db.query(CreatorProfileIntelligence).filter(
        CreatorProfileIntelligence.creator_id == user_id,
    ).first()
    summary = db.query(CreatorIntelligenceSummary).filter(
        CreatorIntelligenceSummary.creator_id == user_id,
    ).first()
    memories = db.query(CreatorMemory).filter(
        CreatorMemory.user_id == user_id,
    ).order_by(CreatorMemory.created_at.desc()).all()

    node_confidences = [
        n.confidence_score for n in db.query(CreatorKnowledgeNode)
        .filter(CreatorKnowledgeNode.creator_id == user_id)
        .all()
    ]

    memory_sources = {}
    for mem in memories:
        memory_sources[mem.source] = memory_sources.get(mem.source, 0) + 1

    report = {
        "user_email": user.email,
        "user_id": user_id,
        "videos": {
            "total": total_videos,
            "with_intelligence": total_vi,
        },
        "knowledge_nodes": {
            "total": total_nodes,
            "avg_confidence": round(
                sum(node_confidences) / len(node_confidences), 4
            ) if node_confidences else 0.0,
            "max_confidence": round(max(node_confidences), 4) if node_confidences else 0.0,
            "min_confidence": round(min(node_confidences), 4) if node_confidences else 0.0,
        },
        "profile": {
            "exists": profile is not None,
            "confidence": round(profile.confidence_score, 4) if profile else None,
            "knowledge_count": profile.knowledge_count if profile else None,
            "last_updated": str(profile.last_updated_at) if profile else None,
        },
        "summary": {
            "exists": summary is not None,
            "confidence": round(summary.confidence_score, 4) if summary else None,
            "version": summary.summary_version if summary else None,
            "generated_at": str(summary.generated_at) if summary else None,
        },
        "memories": {
            "total": len(memories),
            "by_source": memory_sources,
            "items": [],
        },
        "confidence_chain": {},
    }

    if verbose:
        for mem in memories[:20]:
            report["memories"]["items"].append({
                "id": mem.id,
                "type": mem.memory_type,
                "source": mem.source,
                "importance": mem.importance_score,
                "title": mem.title[:80],
            })

    confidence_chain = {}
    if node_confidences:
        confidence_chain["knowledge_max"] = report["knowledge_nodes"]["max_confidence"]
    else:
        confidence_chain["knowledge_max"] = None

    if profile:
        cp = report["profile"]["confidence"]
        ck = confidence_chain["knowledge_max"]
        confidence_chain["profile"] = cp
        if cp is not None and ck is not None:
            confidence_chain["profile_ok"] = cp <= ck
        else:
            confidence_chain["profile_ok"] = None
    else:
        confidence_chain["profile"] = None
        confidence_chain["profile_ok"] = None

    if summary:
        cs = report["summary"]["confidence"]
        cp = confidence_chain["profile"]
        confidence_chain["summary"] = cs
        if cs is not None and cp is not None:
            confidence_chain["summary_ok"] = cs <= cp
        else:
            confidence_chain["summary_ok"] = None
    else:
        confidence_chain["summary"] = None
        confidence_chain["summary_ok"] = None

    if memories:
        max_memory_importance = max(m.importance_score for m in memories)
        cs = confidence_chain["summary"] or confidence_chain["profile"]
        confidence_chain["memory_max"] = round(max_memory_importance, 4)
        if cs is not None:
            confidence_chain["memory_ok"] = max_memory_importance <= cs
        else:
            confidence_chain["memory_ok"] = None
    else:
        confidence_chain["memory_max"] = None
        confidence_chain["memory_ok"] = None

    report["confidence_chain"] = confidence_chain

    return report


def print_report(report: dict):
    sep = "=" * 60
    print()
    print(sep)
    print(f"  Creator Intelligence Health Report")
    print(f"  User: {report['user_email']} (ID: {report['user_id']})")
    print(sep)

    print(f"\n{'Videos':.<30} {report['videos']['total']}")
    print(f"{'Video Intelligence':.<30} {report['videos']['with_intelligence']}/{report['videos']['total']}")

    missing = report['videos']['total'] - report['videos']['with_intelligence']
    if missing > 0:
        print(f"  ⚠  {missing} videos missing intelligence extraction")

    print(f"\n{'Knowledge Nodes':.<30} {report['knowledge_nodes']['total']}")
    print(f"{'  Avg Confidence':.<30} {report['knowledge_nodes']['avg_confidence']}")
    print(f"{'  Max Confidence':.<30} {report['knowledge_nodes']['max_confidence']}")

    print(f"\n{'Profile Intelligence':.<30}", end="")
    if report["profile"]["exists"]:
        print(f" generated")
        print(f"{'  Confidence':.<30} {report['profile']['confidence']}")
        print(f"{'  Knowledge Count':.<30} {report['profile']['knowledge_count']}")
    else:
        print(f" NOT GENERATED")

    print(f"\n{'Intelligence Summary':.<30}", end="")
    if report["summary"]["exists"]:
        print(f" generated")
        print(f"{'  Confidence':.<30} {report['summary']['confidence']}")
        print(f"{'  Version':.<30} {report['summary']['version']}")
    else:
        print(f" NOT GENERATED")

    print(f"\n{'Memories':.<30} {report['memories']['total']}")
    for source, count in sorted(report["memories"]["by_source"].items()):
        print(f"{f'  {source}':.<30} {count}")

    print(f"\n{'Confidence Chain':.<30}")
    chain = report["confidence_chain"]
    print(f"{'  Knowledge (max)':.<30} {chain['knowledge_max']}")
    print(f"{'  Profile':.<30} {chain['profile']} {'✓' if chain.get('profile_ok') else '✗' if chain.get('profile_ok') is False else ''}")
    print(f"{'  Summary':.<30} {chain['summary']} {'✓' if chain.get('summary_ok') else '✗' if chain.get('summary_ok') is False else ''}")
    print(f"{'  Memory (max)':.<30} {chain['memory_max']} {'✓' if chain.get('memory_ok') else '✗' if chain.get('memory_ok') is False else ''}")

    all_ok = all([
        report["videos"]["with_intelligence"] > 0,
        report["knowledge_nodes"]["total"] > 0,
        report["profile"]["exists"],
        report["summary"]["exists"],
        chain.get("profile_ok") is not False,
        chain.get("summary_ok") is not False,
        chain.get("memory_ok") is not False,
    ])

    print(f"\n{'─' * 60}")
    if all_ok:
        print(f"  STATUS: HEALTHY — All intelligence layers operational")
    else:
        issues = []
        if report["videos"]["with_intelligence"] == 0:
            issues.append("No video intelligence found")
        if report["knowledge_nodes"]["total"] == 0:
            issues.append("No knowledge nodes — run Knowledge Graph sync")
        if not report["profile"]["exists"]:
            issues.append("Profile not generated — run Profile Intelligence sync")
        if not report["summary"]["exists"]:
            issues.append("Summary not generated — run Intelligence Summary sync")
        if chain.get("profile_ok") is False:
            issues.append("Confiance chain broken: profile > knowledge confidence")
        if chain.get("summary_ok") is False:
            issues.append("Confidence chain broken: summary > profile confidence")
        if chain.get("memory_ok") is False:
            issues.append("Confidence chain broken: memory > source confidence")

        print(f"  STATUS: ISSUES FOUND")
        for issue in issues:
            print(f"    • {issue}")

    print(f"{'─' * 60}\n")


def main():
    parser = argparse.ArgumentParser(
        description="Creator OS Intelligence Pipeline Health Report",
    )
    parser.add_argument(
        "--email", required=True,
        help="Email of the creator to inspect",
    )
    parser.add_argument(
        "--verbose", action="store_true",
        help="Show memory details",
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

        if args.verbose and report["memories"]["items"]:
            print("Recent Memories:")
            for m in report["memories"]["items"]:
                print(f"  [{m['id']}] {m['type']:25s} | {m['source']:25s} | "
                      f"imp={m['importance']:.2f} | {m['title']}")
            print()

    finally:
        db.close()


if __name__ == "__main__":
    main()
