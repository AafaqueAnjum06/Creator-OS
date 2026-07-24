import hashlib
import json
from typing import Any

from sqlalchemy.orm import Session

from app.core.logger import logger
from app.repositories.creator_profile_intelligence_repository import (
    CreatorProfileIntelligenceRepository,
)
from app.repositories.creator_intelligence_summary_repository import (
    CreatorIntelligenceSummaryRepository,
)
from app.services.creator_memory_service import (
    CreatorMemoryService,
    calculate_downstream_confidence,
    SUMMARY_SOURCE_FACTOR,
)
from app.repositories.creator_memory_repository import CreatorMemoryRepository

SUMMARY_VERSION = "2.0"
CONFIDENCE_CHANGE_THRESHOLD = 0.1
MAX_SUMMARY_LENGTH = 2000


def _compute_profile_hash(profile_data: dict, confidence: float) -> str:
    payload = {
        "version": profile_data.get("version", ""),
        "confidence": round(confidence, 4),
        "strengths": profile_data.get("strengths", []),
        "weaknesses": profile_data.get("weaknesses", []),
        "winning_patterns": [
            {k: p.get(k) for k in ("claim", "evidence_count", "impact_score", "conditions")}
            for p in profile_data.get("winning_patterns", [])
        ],
        "losing_patterns": [
            {k: p.get(k) for k in ("claim", "evidence_count", "impact_score", "conditions")}
            for p in profile_data.get("losing_patterns", [])
        ],
        "audience": profile_data.get("audience", {}),
        "content_identity": profile_data.get("content_identity", {}),
    }
    raw = json.dumps(payload, sort_keys=True, default=str)
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


def _format_confidence_label(score: float) -> str:
    if score >= 0.8:
        return "high confidence"
    elif score >= 0.6:
        return "moderate confidence"
    elif score >= 0.4:
        return "fair confidence"
    else:
        return "low confidence"


def _build_structured_summary(profile_data: dict, confidence: float) -> str:
    parts = []

    identity = profile_data.get("content_identity", {})
    audience = profile_data.get("audience", {})
    winning = profile_data.get("winning_patterns", [])
    losing = profile_data.get("losing_patterns", [])
    strengths = profile_data.get("strengths", [])
    weaknesses = profile_data.get("weaknesses", [])

    identity_desc = identity.get("description", "")
    if identity_desc:
        parts.append(identity_desc)
    else:
        formats = identity.get("dominant_formats", [])
        styles = identity.get("dominant_styles", [])
        identity_parts = []
        if formats:
            identity_parts.append(f"creates {', '.join(formats[:3])}")
        if styles:
            identity_parts.append(f"with a {', '.join(styles[:3])} style")
        if identity_parts:
            parts.append(f"This creator {', '.join(identity_parts)}.")

    if audience:
        aud_parts = []
        difficulties = audience.get("top_difficulty_levels", [])
        if difficulties:
            aud_parts.append(f"targeting {', '.join(difficulties[:3])} level viewers")
        aud_desc = audience.get("description", "")
        if aud_desc:
            aud_parts.append(aud_desc)
        if aud_parts:
            parts.append(f"Audience: {'. '.join(aud_parts)}.")

    if winning:
        parts.append(f"Strongest content strategies ({len(winning)} identified):")
        for i, p in enumerate(winning[:5], 1):
            conds = p.get("conditions", {})
            cond_str = f" ({', '.join(f'{k}: {v}' for k, v in conds.items())})" if conds else ""
            parts.append(
                f"  {i}. {p['claim']}{cond_str} — "
                f"supported by {p['evidence_count']} videos, "
                f"confidence: {p.get('confidence_score', 0):.0%}"
            )

    if losing:
        parts.append(f"Underperforming patterns ({len(losing)} identified):")
        for i, p in enumerate(losing[:3], 1):
            conds = p.get("conditions", {})
            cond_str = f" ({', '.join(f'{k}: {v}' for k, v in conds.items())})" if conds else ""
            parts.append(
                f"  {i}. {p['claim']}{cond_str} — "
                f"supported by {p['evidence_count']} videos"
            )

    if strengths:
        parts.append(f"Key strengths: {'; '.join(strengths[:3])}.")

    if weaknesses:
        parts.append(f"Areas for improvement: {'; '.join(weaknesses[:3])}.")

    conf_label = _format_confidence_label(confidence)
    parts.append(
        f"Intelligence confidence: {conf_label} ({confidence:.0%}) based on "
        f"cumulative evidence across all data sources."
    )

    return "\n\n".join(parts)


class CreatorIntelligenceSummaryService:

    @staticmethod
    def get_summary(
        db: Session,
        creator_id: int,
    ) -> dict | None:
        summary = CreatorIntelligenceSummaryRepository.get_by_creator_id(
            db, creator_id,
        )
        if not summary:
            return None
        return {
            "id": summary.id,
            "creator_id": summary.creator_id,
            "summary_text": summary.summary_text,
            "summary_version": summary.summary_version,
            "source_profile_version": summary.source_profile_version,
            "source_profile_hash": summary.source_profile_hash,
            "confidence_score": summary.confidence_score,
            "generated_at": summary.generated_at,
            "created_at": summary.created_at,
            "updated_at": summary.updated_at,
        }

    @staticmethod
    def generate_summary(
        db: Session,
        creator_id: int,
    ) -> dict:
        existing_summary = CreatorIntelligenceSummaryRepository.get_by_creator_id(
            db, creator_id,
        )

        profile = CreatorProfileIntelligenceRepository.get_by_creator_id(
            db, creator_id,
        )
        if not profile:
            logger.info(
                "IntelligenceSummary: no profile for creator_id=%d",
                creator_id,
            )
            return {"generated": False, "reason": "no_profile"}

        profile_data = profile.profile_data or {}
        profile_confidence = profile.confidence_score or 0.0
        profile_version = profile_data.get("version", "1.0")
        profile_hash = _compute_profile_hash(profile_data, profile_confidence)

        needs_regeneration = CreatorIntelligenceSummaryService._needs_regeneration(
            existing_summary, profile_version, profile_hash, profile_confidence,
        )

        if not needs_regeneration:
            logger.info(
                "IntelligenceSummary: skipped for creator_id=%d (no changes)",
                creator_id,
            )
            return {
                "generated": False,
                "updated": False,
                "reason": "no_changes",
                "confidence_score": existing_summary.confidence_score if existing_summary else 0.0,
            }

        summary_text = _build_structured_summary(profile_data, profile_confidence)

        if len(summary_text) > MAX_SUMMARY_LENGTH:
            summary_text = summary_text[:MAX_SUMMARY_LENGTH]

        CreatorIntelligenceSummaryRepository.upsert(
            db,
            creator_id=creator_id,
            summary_text=summary_text,
            summary_version=SUMMARY_VERSION,
            source_profile_version=profile_version,
            source_profile_hash=profile_hash,
            confidence_score=profile_confidence,
        )
        db.flush()

        memory_linked = CreatorIntelligenceSummaryService._sync_memory(
            db, creator_id, summary_text, profile_confidence,
        )

        logger.info(
            "IntelligenceSummary: generated for creator_id=%d confidence=%f",
            creator_id, profile_confidence,
        )

        return {
            "generated": True,
            "updated": existing_summary is not None,
            "summary_text": summary_text,
            "confidence_score": profile_confidence,
            "memory_linked": memory_linked,
        }

    @staticmethod
    def _needs_regeneration(
        existing_summary: Any,
        profile_version: str,
        profile_hash: str,
        profile_confidence: float,
    ) -> bool:
        if not existing_summary:
            return True

        if existing_summary.source_profile_version != profile_version:
            return True

        if existing_summary.source_profile_hash != profile_hash:
            return True

        if abs(existing_summary.confidence_score - profile_confidence) >= CONFIDENCE_CHANGE_THRESHOLD:
            return True

        return False

    @staticmethod
    def _sync_memory(
        db: Session,
        creator_id: int,
        summary_text: str,
        confidence: float,
    ) -> bool:
        if confidence < 0.5:
            return False

        title = "Creator intelligence narrative"

        first_sentence = summary_text.split(".")[0].strip() if "." in summary_text else summary_text
        content_parts = [summary_text]
        content_parts.append(f"Confidence: {confidence:.0%}")
        content = " | ".join(content_parts)

        memory_importance = calculate_downstream_confidence(
            confidence, SUMMARY_SOURCE_FACTOR,
        )

        existing_memories = CreatorMemoryRepository.get_by_source(
            db, creator_id, "intelligence_summary",
        )
        if existing_memories:
            mem = existing_memories[0]
            CreatorMemoryRepository.update(
                db, mem,
                title=title[:255],
                content=content[:2000],
                importance_score=memory_importance,
            )
        else:
            CreatorMemoryService.create_memory(
                db,
                user_id=creator_id,
                memory_type="ai_observation",
                title=title[:255],
                content=content[:2000],
                importance_score=memory_importance,
                source="intelligence_summary",
            )
        return True
