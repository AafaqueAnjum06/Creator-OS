import hashlib
import os


TEST_MODE_ENV_VAR = "TEST_MODE"


def is_test_mode() -> bool:
    return os.environ.get(TEST_MODE_ENV_VAR, "").strip().lower() == "true"


def _hash_prompt(prompt: str) -> str:
    return hashlib.sha256(prompt.encode("utf-8")).hexdigest()


def _get_seed(prompt: str) -> int:
    return int(_hash_prompt(prompt), 16)


_CANNED_RESPONSES: dict[str, dict] = {
    "insights": {
        "topic": "Content Performance Analysis",
        "sub_topics": ["audience retention", "engagement metrics", "content strategy"],
        "content_format": "analysis",
        "target_audience": "Content creators optimizing their YouTube strategy",
        "difficulty_level": "intermediate",
        "hook_type": "curiosity_gap",
        "structure_pattern": ["introduction", "data overview", "key findings", "recommendations"],
        "style": "educational",
        "emotional_trigger": "aspiration",
        "keywords": ["youtube growth", "content strategy", "audience insights", "engagement"],
        "ai_summary": "This deterministic analysis evaluates content performance against channel benchmarks.",
        "ai_reasoning": "Test mode deterministic response derived from prompt hash.",
        "performance_context": "above_average",
        "confidence_score": 0.85,
    },
    "recommendations": {
        "recommendation_type": "content_strategy",
        "title": "Increase upload frequency to capitalize on current momentum",
        "description": "Consistent uploads correlate strongly with sustained view growth.",
        "reasoning": "Based on deterministic analysis of historical performance patterns.",
        "expected_outcome": {"views_comparison": "higher", "impact_level": "high", "estimated_improvement": "78%"},
        "confidence_score": 0.78,
    },
    "scores": {
        "overall_score": 72.4,
        "consistency_score": 68.0,
        "growth_score": 78.5,
        "engagement_score": 70.2,
        "content_quality_score": 73.0,
        "trend": "improving",
        "percentile_rank": 65.0,
        "confidence": 0.85,
    },
    "growth_analysis": {
        "views_growth": 12.5,
        "likes_growth": 8.3,
        "comments_growth": 15.1,
        "uploads_growth": 5.0,
        "trend_direction": "up",
        "has_comparison": True,
        "growth_status": "accelerating",
        "growth_explanation": "Your channel is accelerating with deterministic growth metrics across all key indicators.",
        "confidence": 0.85,
    },
    "content_ideas": {
        "ideas": [
            {
                "title": "How I Doubled My Views in 30 Days",
                "format": "educational",
                "hook": "curiosity_gap",
                "estimated_impact": "high",
                "rationale": "Case study content consistently drives strong engagement.",
            },
            {
                "title": "The Hidden Algorithm Signal Most Creators Ignore",
                "format": "analysis",
                "hook": "curiosity_gap",
                "estimated_impact": "medium",
                "rationale": "Algorithm deep-dives appeal to a broad creator audience.",
            },
            {
                "title": "Why Your Last 3 Videos Underperformed (Data Breakdown)",
                "format": "tutorial",
                "hook": "problem-solution",
                "estimated_impact": "high",
                "rationale": "Performance post-mortems are highly actionable for viewers.",
            },
        ],
    },
    "summary": {
        "summary_text": "This creator demonstrates consistent strength in educational content with above-average audience retention. "
        "The dominant content format is analysis-based tutorials that resonate well with an intermediate-level audience. "
        "Growth metrics indicate accelerating momentum driven by regular uploads and strong community engagement. "
        "Areas for improvement include diversifying hook types and experimenting with shorter-form content. "
        "Overall confidence in this intelligence is high based on the volume of supporting evidence.",
        "confidence_score": 0.85,
        "summary_version": "1.0",
    },
}


def get_deterministic_response(prompt: str, response_type: str) -> dict:
    lower = prompt.lower()
    seed = _get_seed(prompt)

    if response_type in _CANNED_RESPONSES:
        result = dict(_CANNED_RESPONSES[response_type])

        if response_type == "scores":
            offset = (seed % 21) - 10
            result["overall_score"] = round(max(0.0, min(100.0, result["overall_score"] + offset)), 1)

        if response_type in ("recommendations", "insights"):
            deterministic_confidence = round(0.5 + (seed % 100) / 200.0, 4)
            if "confidence_score" in result:
                result["confidence_score"] = deterministic_confidence

        if response_type == "insights":
            if "growth" in lower or "trend" in lower:
                result["topic"] = "Growth Trend Analysis"

        return result

    return {
        "response_type": response_type,
        "content": f"Deterministic response for prompt hash: {_hash_prompt(prompt)[:16]}",
        "seed": seed,
    }
