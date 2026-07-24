from fastapi import APIRouter
from fastapi import Depends

from app.api.dependencies import get_current_user
from app.schemas.user import CurrentUser
from app.core.logger import logger
from pydantic import BaseModel


class FeedbackInput(BaseModel):
    feedback_type: str
    content: str
    url: str = ""


router = APIRouter(
    prefix="/feedback",
    tags=["Feedback"],
)


@router.post("")
def submit_feedback(
    body: FeedbackInput,
    current_user: CurrentUser = Depends(get_current_user),
):
    logger.info(
        "Feedback from user_id=%d type=%s: %s (url=%s)",
        current_user.id, body.feedback_type, body.content, body.url,
    )
    return {"success": True, "data": {"status": "received"}}
