from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.dependencies import get_db, get_current_user
from app.models.user import User
from app.schemas.common import SuccessResponse
from app.schemas.feature_flag import (
    FeatureFlagListData,
    FeatureFlagData,
    FeatureFlagToggleData,
)
from app.services.feature_flag_service import FeatureFlagService

router = APIRouter(
    prefix="/feature-flags",
    tags=["Feature Flags"],
)


@router.get("", response_model=SuccessResponse[FeatureFlagListData])
def get_feature_flags(
    db: Session = Depends(get_db),
):
    flags = FeatureFlagService.get_all_flags(db)
    return {
        "success": True,
        "data": {
            "flags": flags,
        },
    }


@router.get("/user", response_model=SuccessResponse[FeatureFlagListData])
def get_user_feature_flags(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    flags = FeatureFlagService.get_user_flags(db, current_user.id)
    return {
        "success": True,
        "data": {
            "flags": flags,
        },
    }


@router.get("/check/{flag_name}", response_model=SuccessResponse[dict])
def check_feature_flag(
    flag_name: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    enabled = FeatureFlagService.is_enabled(db, flag_name, current_user.id)
    return {
        "success": True,
        "data": {
            "flag": flag_name,
            "enabled": enabled,
        },
    }


@router.post("/{flag_id}/toggle", response_model=SuccessResponse[FeatureFlagData])
def toggle_feature_flag(
    flag_id: int,
    body: FeatureFlagToggleData,
    db: Session = Depends(get_db),
):
    result = FeatureFlagService.set_flag(db, flag_id, body.enabled)
    if not result:
        raise HTTPException(status_code=404, detail="Feature flag not found")
    db.commit()
    return {
        "success": True,
        "data": result,
    }


@router.post("/{flag_id}/assign/{user_id}", response_model=SuccessResponse[dict])
def assign_feature_flag(
    flag_id: int,
    user_id: int,
    db: Session = Depends(get_db),
):
    result = FeatureFlagService.assign_to_user(db, flag_id, user_id)
    if not result:
        raise HTTPException(status_code=404, detail="Feature flag not found")
    db.commit()
    return {
        "success": True,
        "data": {"assigned": True},
    }


@router.delete("/{flag_id}/assign/{user_id}", response_model=SuccessResponse[dict])
def remove_user_feature_flag(
    flag_id: int,
    user_id: int,
    db: Session = Depends(get_db),
):
    result = FeatureFlagService.remove_from_user(db, flag_id, user_id)
    if not result:
        raise HTTPException(status_code=404, detail="Feature flag not found")
    db.commit()
    return {
        "success": True,
        "data": {"removed": True},
    }
