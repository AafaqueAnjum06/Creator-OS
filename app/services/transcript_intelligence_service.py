import hashlib
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.logger import logger
from app.models.video import Video
from app.models.channel import Channel
from app.repositories.video_transcript_intelligence_repository import (
    VideoTranscriptIntelligenceRepository,
)
from app.services.transcript_provider import TranscriptProvider
from app.services.ai_engine.llm.llm_utils import call_llm_and_parse

EXTRACTION_PROMPT_VERSION = "1.0"
MAX_EXTRACTION_PER_SYNC = 20
MAX_TRANSCRIPT_CHARS = 5000


VALID_TEACHING_STYLES = frozenset({
    "step_by_step", "conceptual", "storytelling", "comparison",
    "demonstration", "lecture", "conversation", "other",
})
VALID_COMPLEXITY_LEVELS = frozenset({
    "beginner", "intermediate", "advanced", "mixed",
})


def _compute_transcript_hash(transcript_text: str) -> str:
    return hashlib.sha256(transcript_text.encode()).hexdigest()


def _truncate_transcript(transcript_text: str, max_chars: int = MAX_TRANSCRIPT_CHARS) -> str:
    if len(transcript_text) <= max_chars:
        return transcript_text
    truncated = transcript_text[:max_chars]
    last_space = truncated.rfind(" ")
    if last_space > 0:
        truncated = truncated[:last_space]
    return truncated


def _build_extraction_prompt(transcript_text: str) -> str:
    return (
        "You are an expert video content analyst. Analyze this video transcript "
        "and extract structured intelligence about the video's content and delivery.\n\n"
        "TRANSCRIPT:\n"
        f"{transcript_text}\n\n"
        "Return ONLY valid JSON with this exact structure, no other text:\n"
        "{\n"
        '  "hook_analysis": {\n'
        '    "type": "problem|promise|curiosity|storytelling|question|statistic|other",\n'
        '    "strength": 0.0,\n'
        '    "description": "brief description of the hook"\n'
        "  },\n"
        '  "structure_analysis": [\n'
        '    "introduction",\n'
        '    "teaching",\n'
        '    "examples",\n'
        '    "demo",\n'
        '    "cta"\n'
        "  ],\n"
        '  "teaching_style": "step_by_step|conceptual|storytelling|comparison|demonstration|lecture|conversation|other",\n'
        '  "complexity_level": "beginner|intermediate|advanced|mixed",\n'
        '  "cta_analysis": {\n'
        '    "present": true,\n'
        '    "timing": "start|middle|end|multiple",\n'
        '    "type": "subscribe|like|comment|watch_next|external_link|other"\n'
        "  },\n"
        '  "key_concepts": ["concept1", "concept2"],\n'
        '  "summary": "2-3 sentence summary of what this video covers"\n'
        "}\n\n"
        "Rules:\n"
        "- hook_analysis.type: classify the opening hook approach\n"
        "- hook_analysis.strength: 0.0 (weak/none) to 1.0 (very strong hook)\n"
        "- structure_analysis: 2-8 logical sections in order\n"
        "- teaching_style: pick the single best match\n"
        "- complexity_level: pick the single best match\n"
        "- cta_analysis.present: false if no call to action found\n"
        "- cta_analysis.timing: when does the CTA appear\n"
        "- cta_analysis.type: what type of CTA\n"
        "- key_concepts: 3-10 important topics from the video\n"
        "- summary: concise, factual, informative\n"
        "- If hook is unclear, mark type as 'other' with low strength\n"
        "- Never invent details not supported by the transcript"
    )


def _validate_extraction(data: dict) -> dict | None:
    required = ["hook_analysis", "structure_analysis", "teaching_style",
                 "complexity_level", "cta_analysis", "key_concepts", "summary"]
    for field in required:
        if field not in data:
            logger.warning("TranscriptIntelligence: missing field '%s' in LLM response", field)
            return None

    hook = data.get("hook_analysis", {})
    if not isinstance(hook, dict):
        data["hook_analysis"] = {"type": "other", "strength": 0.0, "description": ""}
    else:
        if "type" not in hook:
            hook["type"] = "other"
        if "strength" not in hook:
            hook["strength"] = 0.0
        else:
            hook["strength"] = max(0.0, min(1.0, float(hook["strength"])))

    if not isinstance(data.get("structure_analysis"), list):
        data["structure_analysis"] = []

    ts = data.get("teaching_style", "")
    if ts not in VALID_TEACHING_STYLES:
        data["teaching_style"] = "other"

    cl = data.get("complexity_level", "")
    if cl not in VALID_COMPLEXITY_LEVELS:
        data["complexity_level"] = "intermediate"

    cta = data.get("cta_analysis", {})
    if not isinstance(cta, dict):
        data["cta_analysis"] = {"present": False, "timing": None, "type": None}

    if not isinstance(data.get("key_concepts"), list):
        data["key_concepts"] = []

    if not isinstance(data.get("summary"), str) or not data["summary"].strip():
        data["summary"] = "Transcript analysis unavailable"

    return data


class TranscriptIntelligenceService:

    @staticmethod
    def extract_for_video(
        db: Session,
        video: Video,
    ) -> dict | None:
        video_id = video.id
        existing = VideoTranscriptIntelligenceRepository.get_by_video_id(db, video_id)
        youtube_id = video.youtube_video_id

        transcript_text = TranscriptProvider.get_instance().get_transcript(youtube_id)
        if not transcript_text:
            logger.info(
                "TranscriptIntelligence: no transcript for video_id=%d youtube_id=%s",
                video_id, youtube_id,
            )
            return None

        transcript_hash = _compute_transcript_hash(transcript_text)

        if existing and existing.transcript_hash == transcript_hash:
            logger.debug(
                "TranscriptIntelligence: skipping video_id=%d, transcript unchanged",
                video_id,
            )
            return None

        channel_id = video.channel_id
        channel = db.query(Channel).filter(Channel.id == channel_id).first()
        if not channel:
            logger.warning("TranscriptIntelligence: channel not found for video_id=%d", video_id)
            return None

        user_id = channel.user_id
        truncated = _truncate_transcript(transcript_text)
        prompt = _build_extraction_prompt(truncated)

        parsed = call_llm_and_parse(
            db,
            prompt,
            user_id=user_id,
            task_type="transcript_intelligence_extraction",
            video_id=video_id,
        )
        if parsed is None:
            return None

        validated = _validate_extraction(parsed)

        if not validated:
            logger.warning(
                "TranscriptIntelligence: validation failed for video_id=%d", video_id,
            )
            return None

        extracted = VideoTranscriptIntelligenceRepository.upsert(
            db,
            video_id=video_id,
            user_id=user_id,
            channel_id=channel_id,
            hook_analysis=validated.get("hook_analysis"),
            structure_analysis=validated.get("structure_analysis", []),
            teaching_style=validated.get("teaching_style", "other"),
            complexity_level=validated.get("complexity_level", "intermediate"),
            cta_analysis=validated.get("cta_analysis"),
            key_concepts=validated.get("key_concepts", []),
            summary=validated.get("summary"),
            confidence_score=0.8,
            extraction_version=EXTRACTION_PROMPT_VERSION,
            transcript_hash=transcript_hash,
        )

        logger.info(
            "TranscriptIntelligence: extracted for video_id=%d",
            video_id,
        )

        return {
            "video_id": video_id,
            "teaching_style": extracted.teaching_style,
            "complexity_level": extracted.complexity_level,
        }

    @staticmethod
    def extract_for_channel(
        db: Session,
        channel_id: int,
        max_videos: int = MAX_EXTRACTION_PER_SYNC,
    ) -> dict:
        videos = (
            db.query(Video)
            .filter(Video.channel_id == channel_id)
            .order_by(Video.published_at.desc())
            .all()
        )

        if not videos:
            return {"extracted": 0, "skipped": 0, "failed": 0, "errors": []}

        video_hashes = {}
        for v in videos:
            transcript = TranscriptProvider.get_instance().get_transcript(v.youtube_video_id)
            if transcript:
                video_hashes[v.id] = _compute_transcript_hash(transcript)

        if not video_hashes:
            return {"extracted": 0, "skipped": 0, "failed": 0, "errors": []}

        needing = VideoTranscriptIntelligenceRepository.get_needing_extraction(
            db,
            channel_id,
            [(vid, h) for vid, h in video_hashes.items()],
            limit=max_videos,
        )
        needing_set = set(needing)

        matching_videos = {v.id: v for v in videos}

        results = {"extracted": 0, "skipped": 0, "failed": 0, "errors": []}
        for vid, h in video_hashes.items():
            if vid not in needing_set:
                results["skipped"] += 1
                continue

            video = matching_videos.get(vid)
            if not video:
                results["skipped"] += 1
                continue

            try:
                outcome = TranscriptIntelligenceService.extract_for_video(db, video)
                if outcome:
                    results["extracted"] += 1
                else:
                    results["failed"] += 1
                    results["errors"].append({"video_id": vid, "error": "extraction returned no result"})
            except Exception as e:
                results["failed"] += 1
                results["errors"].append({"video_id": vid, "error": str(e)})

        logger.info(
            "TranscriptIntelligence: channel_id=%d extracted=%d skipped=%d failed=%d",
            channel_id, results["extracted"], results["skipped"], results["failed"],
        )

        return results
