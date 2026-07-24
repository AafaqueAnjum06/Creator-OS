import asyncio
import json

from sqlalchemy.orm import Session

from app.core.logger import logger
from app.services.ai_engine.llm.factory import get_llm
from app.services.ai_engine.llm.usage_logger import log_llm_usage


def call_llm_and_parse(
    db: Session,
    prompt: str,
    *,
    user_id: int,
    task_type: str,
    video_id: int,
) -> dict | None:
    try:
        llm = get_llm()
        result = asyncio.run(llm.generate(prompt))

        log_llm_usage(
            db,
            user_id=user_id,
            result=result,
            task_type=task_type,
            success=True,
        )
        db.flush()

        raw = result.content
        raw = raw.removeprefix("```json").removesuffix("```").strip()

        if not raw:
            logger.warning(
                "%s: LLM returned empty for video_id=%d", task_type, video_id,
            )
            return None

        return json.loads(raw)

    except json.JSONDecodeError as e:
        logger.warning(
            "%s: invalid JSON for video_id=%d: %s", task_type, video_id, str(e),
        )
        log_llm_usage(
            db,
            user_id=user_id,
            task_type=task_type,
            success=False,
            error=f"Invalid JSON: {str(e)}",
        )
        db.flush()
        return None

    except ValueError as e:
        logger.warning(
            "%s: LLM provider error for video_id=%d: %s", task_type, video_id, str(e),
        )
        log_llm_usage(
            db,
            user_id=user_id,
            task_type=task_type,
            success=False,
            error=str(e),
        )
        db.flush()
        return None

    except Exception as e:
        logger.warning(
            "%s: extraction failed for video_id=%d: %s", task_type, video_id, str(e),
        )
        log_llm_usage(
            db,
            user_id=user_id,
            task_type=task_type,
            success=False,
            error=str(e),
        )
        db.flush()
        return None
