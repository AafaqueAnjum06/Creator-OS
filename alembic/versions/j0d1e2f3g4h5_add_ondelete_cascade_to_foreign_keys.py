"""Add ON DELETE CASCADE to all foreign keys for referential integrity

Revision ID: j0d1e2f3g4h5
Revises: i9c0d1e2f3g4
Create Date: 2026-06-29 15:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "j0d1e2f3g4h5"
down_revision: Union[str, Sequence[str], None] = "i9c0d1e2f3g4"


def upgrade() -> None:
    # PostgreSQL-specific constraints that need dropping and recreating.
    # SQLite is not supported for ALTER constraints - use batch mode.
    # This migration is designed for PostgreSQL production databases.

    # --- channels -> users ---
    op.drop_constraint("channels_user_id_fkey", "channels", type_="foreignkey")
    op.create_foreign_key(
        "channels_user_id_fkey", "channels", "users",
        ["user_id"], ["id"], ondelete="CASCADE",
    )

    # --- videos -> channels ---
    op.drop_constraint("videos_channel_id_fkey", "videos", type_="foreignkey")
    op.create_foreign_key(
        "videos_channel_id_fkey", "videos", "channels",
        ["channel_id"], ["id"], ondelete="CASCADE",
    )

    # --- video_analytics -> videos ---
    op.drop_constraint("video_analytics_video_id_fkey", "video_analytics", type_="foreignkey")
    op.create_foreign_key(
        "video_analytics_video_id_fkey", "video_analytics", "videos",
        ["video_id"], ["id"], ondelete="CASCADE",
    )

    # --- video_analytics_snapshots -> videos ---
    op.drop_constraint("video_analytics_snapshots_video_id_fkey", "video_analytics_snapshots", type_="foreignkey")
    op.create_foreign_key(
        "video_analytics_snapshots_video_id_fkey", "video_analytics_snapshots", "videos",
        ["video_id"], ["id"], ondelete="CASCADE",
    )

    # --- recommendations -> users ---
    op.drop_constraint("recommendations_user_id_fkey", "recommendations", type_="foreignkey")
    op.create_foreign_key(
        "recommendations_user_id_fkey", "recommendations", "users",
        ["user_id"], ["id"], ondelete="CASCADE",
    )

    # --- recommendation_feedback -> recommendations ---
    op.drop_constraint("recommendation_feedback_recommendation_id_fkey", "recommendation_feedback", type_="foreignkey")
    op.create_foreign_key(
        "recommendation_feedback_recommendation_id_fkey", "recommendation_feedback", "recommendations",
        ["recommendation_id"], ["id"], ondelete="CASCADE",
    )

    # --- recommendation_feedback -> users ---
    op.drop_constraint("recommendation_feedback_user_id_fkey", "recommendation_feedback", type_="foreignkey")
    op.create_foreign_key(
        "recommendation_feedback_user_id_fkey", "recommendation_feedback", "users",
        ["user_id"], ["id"], ondelete="CASCADE",
    )

    # --- background_jobs -> users ---
    op.drop_constraint("background_jobs_user_id_fkey", "background_jobs", type_="foreignkey")
    op.create_foreign_key(
        "background_jobs_user_id_fkey", "background_jobs", "users",
        ["user_id"], ["id"], ondelete="CASCADE",
    )

    # --- creator_scores -> users ---
    op.drop_constraint("creator_scores_user_id_fkey", "creator_scores", type_="foreignkey")
    op.create_foreign_key(
        "creator_scores_user_id_fkey", "creator_scores", "users",
        ["user_id"], ["id"], ondelete="CASCADE",
    )

    # --- sync_history -> users ---
    op.drop_constraint("sync_history_user_id_fkey", "sync_history", type_="foreignkey")
    op.create_foreign_key(
        "sync_history_user_id_fkey", "sync_history", "users",
        ["user_id"], ["id"], ondelete="CASCADE",
    )

    # --- sync_history -> channels ---
    op.drop_constraint("sync_history_channel_id_fkey", "sync_history", type_="foreignkey")
    op.create_foreign_key(
        "sync_history_channel_id_fkey", "sync_history", "channels",
        ["channel_id"], ["id"], ondelete="CASCADE",
    )

    # --- creator_analysis_runs -> users ---
    op.drop_constraint("creator_analysis_runs_user_id_fkey", "creator_analysis_runs", type_="foreignkey")
    op.create_foreign_key(
        "creator_analysis_runs_user_id_fkey", "creator_analysis_runs", "users",
        ["user_id"], ["id"], ondelete="CASCADE",
    )

    # --- ai_insights -> users ---
    op.drop_constraint("ai_insights_user_id_fkey", "ai_insights", type_="foreignkey")
    op.create_foreign_key(
        "ai_insights_user_id_fkey", "ai_insights", "users",
        ["user_id"], ["id"], ondelete="CASCADE",
    )

    # --- creator_features -> users ---
    op.drop_constraint("creator_features_user_id_fkey", "creator_features", type_="foreignkey")
    op.create_foreign_key(
        "creator_features_user_id_fkey", "creator_features", "users",
        ["user_id"], ["id"], ondelete="CASCADE",
    )

    # --- user_feature_flags -> users ---
    op.drop_constraint("user_feature_flags_user_id_fkey", "user_feature_flags", type_="foreignkey")
    op.create_foreign_key(
        "user_feature_flags_user_id_fkey", "user_feature_flags", "users",
        ["user_id"], ["id"], ondelete="CASCADE",
    )

    # --- user_feature_flags -> feature_flags ---
    op.drop_constraint("user_feature_flags_feature_flag_id_fkey", "user_feature_flags", type_="foreignkey")
    op.create_foreign_key(
        "user_feature_flags_feature_flag_id_fkey", "user_feature_flags", "feature_flags",
        ["feature_flag_id"], ["id"], ondelete="CASCADE",
    )

    # --- llm_usage_logs -> users (SET NULL) ---
    op.drop_constraint("llm_usage_logs_user_id_fkey", "llm_usage_logs", type_="foreignkey")
    op.create_foreign_key(
        "llm_usage_logs_user_id_fkey", "llm_usage_logs", "users",
        ["user_id"], ["id"], ondelete="SET NULL",
    )


def downgrade() -> None:
    # Restore original foreign keys without ON DELETE
    op.drop_constraint("llm_usage_logs_user_id_fkey", "llm_usage_logs", type_="foreignkey")
    op.create_foreign_key(
        "llm_usage_logs_user_id_fkey", "llm_usage_logs", "users",
        ["user_id"], ["id"],
    )

    op.drop_constraint("user_feature_flags_feature_flag_id_fkey", "user_feature_flags", type_="foreignkey")
    op.create_foreign_key(
        "user_feature_flags_feature_flag_id_fkey", "user_feature_flags", "feature_flags",
        ["feature_flag_id"], ["id"],
    )

    op.drop_constraint("user_feature_flags_user_id_fkey", "user_feature_flags", type_="foreignkey")
    op.create_foreign_key(
        "user_feature_flags_user_id_fkey", "user_feature_flags", "users",
        ["user_id"], ["id"],
    )

    op.drop_constraint("creator_features_user_id_fkey", "creator_features", type_="foreignkey")
    op.create_foreign_key(
        "creator_features_user_id_fkey", "creator_features", "users",
        ["user_id"], ["id"],
    )

    op.drop_constraint("ai_insights_user_id_fkey", "ai_insights", type_="foreignkey")
    op.create_foreign_key(
        "ai_insights_user_id_fkey", "ai_insights", "users",
        ["user_id"], ["id"],
    )

    op.drop_constraint("creator_analysis_runs_user_id_fkey", "creator_analysis_runs", type_="foreignkey")
    op.create_foreign_key(
        "creator_analysis_runs_user_id_fkey", "creator_analysis_runs", "users",
        ["user_id"], ["id"],
    )

    op.drop_constraint("sync_history_channel_id_fkey", "sync_history", type_="foreignkey")
    op.create_foreign_key(
        "sync_history_channel_id_fkey", "sync_history", "channels",
        ["channel_id"], ["id"],
    )

    op.drop_constraint("sync_history_user_id_fkey", "sync_history", type_="foreignkey")
    op.create_foreign_key(
        "sync_history_user_id_fkey", "sync_history", "users",
        ["user_id"], ["id"],
    )

    op.drop_constraint("creator_scores_user_id_fkey", "creator_scores", type_="foreignkey")
    op.create_foreign_key(
        "creator_scores_user_id_fkey", "creator_scores", "users",
        ["user_id"], ["id"],
    )

    op.drop_constraint("background_jobs_user_id_fkey", "background_jobs", type_="foreignkey")
    op.create_foreign_key(
        "background_jobs_user_id_fkey", "background_jobs", "users",
        ["user_id"], ["id"],
    )

    op.drop_constraint("recommendation_feedback_user_id_fkey", "recommendation_feedback", type_="foreignkey")
    op.create_foreign_key(
        "recommendation_feedback_user_id_fkey", "recommendation_feedback", "users",
        ["user_id"], ["id"],
    )

    op.drop_constraint("recommendation_feedback_recommendation_id_fkey", "recommendation_feedback", type_="foreignkey")
    op.create_foreign_key(
        "recommendation_feedback_recommendation_id_fkey", "recommendation_feedback", "recommendations",
        ["recommendation_id"], ["id"],
    )

    op.drop_constraint("recommendations_user_id_fkey", "recommendations", type_="foreignkey")
    op.create_foreign_key(
        "recommendations_user_id_fkey", "recommendations", "users",
        ["user_id"], ["id"],
    )

    op.drop_constraint("video_analytics_snapshots_video_id_fkey", "video_analytics_snapshots", type_="foreignkey")
    op.create_foreign_key(
        "video_analytics_snapshots_video_id_fkey", "video_analytics_snapshots", "videos",
        ["video_id"], ["id"],
    )

    op.drop_constraint("video_analytics_video_id_fkey", "video_analytics", type_="foreignkey")
    op.create_foreign_key(
        "video_analytics_video_id_fkey", "video_analytics", "videos",
        ["video_id"], ["id"],
    )

    op.drop_constraint("videos_channel_id_fkey", "videos", type_="foreignkey")
    op.create_foreign_key(
        "videos_channel_id_fkey", "videos", "channels",
        ["channel_id"], ["id"],
    )

    op.drop_constraint("channels_user_id_fkey", "channels", type_="foreignkey")
    op.create_foreign_key(
        "channels_user_id_fkey", "channels", "users",
        ["user_id"], ["id"],
    )
