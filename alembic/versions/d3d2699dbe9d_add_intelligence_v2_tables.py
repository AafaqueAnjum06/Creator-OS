"""add intelligence v2 tables (feature_store, pipeline_executions, evidence, predictions)

Revision ID: d3d2699dbe9d
Revises: 0ac8943839d0
Create Date: 2026-07-08 02:45:34.517217

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "d3d2699dbe9d"
down_revision: Union[str, Sequence[str], None] = "0ac8943839d0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # --- feature_store_records ---
    op.create_table(
        "feature_store_records",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("creator_id", sa.Integer(), nullable=False),
        sa.Column("feature_name", sa.String(128), nullable=False),
        sa.Column("feature_category", sa.String(64), nullable=False),
        sa.Column("feature_version", sa.String(32), nullable=False),
        sa.Column("value_float", sa.Float(), nullable=True),
        sa.Column("value_string", sa.String(1024), nullable=True),
        sa.Column("value_json", postgresql.JSON, nullable=True),
        sa.Column("confidence", sa.Float(), nullable=False, server_default=sa.text("0.0")),
        sa.Column("data_source", sa.String(128), nullable=False),
        sa.Column("algorithm_version", sa.String(32), nullable=False),
        sa.Column("pipeline_execution_id", sa.Integer(), nullable=True),
        sa.Column("metadata_json", postgresql.JSON, nullable=True),
        sa.Column("computed_at", sa.DateTime(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["creator_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_feature_store_records_creator_id", "feature_store_records", ["creator_id"])
    op.create_index("ix_feature_store_records_feature_name", "feature_store_records", ["feature_name"])
    op.create_index("ix_feature_store_records_feature_category", "feature_store_records", ["feature_category"])
    op.create_index("ix_feature_store_lookup", "feature_store_records", ["creator_id", "feature_category", "feature_name"])
    op.create_index("ix_feature_store_versioned", "feature_store_records", ["creator_id", "feature_name", "feature_version"])
    op.create_index("ix_feature_store_freshness", "feature_store_records", ["creator_id", "computed_at"])

    # --- feature_lineage_records ---
    op.create_table(
        "feature_lineage_records",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("creator_id", sa.Integer(), nullable=False),
        sa.Column("output_feature", sa.String(128), nullable=False),
        sa.Column("output_version", sa.String(32), nullable=False),
        sa.Column("input_features", postgresql.JSON, nullable=False),
        sa.Column("transformation", sa.String(256), nullable=False),
        sa.Column("algorithm_version", sa.String(32), nullable=False),
        sa.Column("confidence_aggregation", sa.String(64), nullable=False),
        sa.Column("computed_at", sa.DateTime(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["creator_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_feature_lineage_records_creator_id", "feature_lineage_records", ["creator_id"])
    op.create_index("ix_lineage_output", "feature_lineage_records", ["creator_id", "output_feature", "output_version"])

    # --- pipeline_executions ---
    op.create_table(
        "pipeline_executions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("creator_id", sa.Integer(), nullable=False),
        sa.Column("pipeline_version", sa.String(32), nullable=False),
        sa.Column("execution_uuid", sa.String(64), nullable=False),
        sa.Column("status", sa.String(32), nullable=False, server_default=sa.text("'running'")),
        sa.Column("overall_success", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("total_stages", sa.Integer(), nullable=False),
        sa.Column("completed_stages", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("failed_stages", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("stage_results", postgresql.JSON, nullable=True),
        sa.Column("error_summary", postgresql.JSON, nullable=True),
        sa.Column("algorithm_versions", postgresql.JSON, nullable=True),
        sa.Column("feature_versions", postgresql.JSON, nullable=True),
        sa.Column("dna_version", sa.String(32), nullable=True),
        sa.Column("prediction_version", sa.String(32), nullable=True),
        sa.Column("evidence_version", sa.String(32), nullable=True),
        sa.Column("duration_seconds", sa.Float(), nullable=True),
        sa.Column("triggered_by", sa.String(32), nullable=False, server_default=sa.text("'manual'")),
        sa.Column("is_rollback", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("parent_execution_id", sa.Integer(), nullable=True),
        sa.Column("started_at", sa.DateTime(), nullable=False),
        sa.Column("completed_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["creator_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("execution_uuid"),
    )
    op.create_index("ix_pipeline_executions_creator_id", "pipeline_executions", ["creator_id"])
    op.create_index("ix_pipeline_creator_status", "pipeline_executions", ["creator_id", "status"])
    op.create_index("ix_pipeline_creator_started", "pipeline_executions", ["creator_id", "started_at"])

    # --- prediction_records ---
    op.create_table(
        "prediction_records",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("creator_id", sa.Integer(), nullable=False),
        sa.Column("prediction_type", sa.String(64), nullable=False),
        sa.Column("prediction_version", sa.String(32), nullable=False),
        sa.Column("predicted_value", sa.Float(), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False, server_default=sa.text("0.0")),
        sa.Column("confidence_interval_low", sa.Float(), nullable=True),
        sa.Column("confidence_interval_high", sa.Float(), nullable=True),
        sa.Column("factors", postgresql.JSON, nullable=True),
        sa.Column("forecast_method", sa.String(64), nullable=False),
        sa.Column("is_validated", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("actual_outcome", sa.Float(), nullable=True),
        sa.Column("accuracy_score", sa.Float(), nullable=True),
        sa.Column("prediction_error", sa.Float(), nullable=True),
        sa.Column("validated_at", sa.DateTime(), nullable=True),
        sa.Column("pipeline_execution_id", sa.Integer(), nullable=True),
        sa.Column("predicted_at", sa.DateTime(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["creator_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_prediction_records_creator_id", "prediction_records", ["creator_id"])
    op.create_index("ix_prediction_records_prediction_type", "prediction_records", ["prediction_type"])
    op.create_index("ix_prediction_creator_type", "prediction_records", ["creator_id", "prediction_type"])
    op.create_index("ix_prediction_validation", "prediction_records", ["creator_id", "is_validated"])
    op.create_index("ix_prediction_accuracy", "prediction_records", ["creator_id", "accuracy_score"])

    # --- evidence_records ---
    op.create_table(
        "evidence_records",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("creator_id", sa.Integer(), nullable=False),
        sa.Column("recommendation_id", sa.Integer(), nullable=True),
        sa.Column("evidence_type", sa.String(64), nullable=False),
        sa.Column("evidence_version", sa.String(32), nullable=False),
        sa.Column("claim", sa.Text(), nullable=False),
        sa.Column("supporting_data", postgresql.JSON, nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False, server_default=sa.text("0.0")),
        sa.Column("source_algorithm", sa.String(128), nullable=False),
        sa.Column("source_features", postgresql.JSON, nullable=True),
        sa.Column("source_video_ids", postgresql.JSON, nullable=True),
        sa.Column("is_complete", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("completeness_score", sa.Float(), nullable=True),
        sa.Column("expires_at", sa.DateTime(), nullable=True),
        sa.Column("lineage_hash", sa.String(64), nullable=True),
        sa.Column("pipeline_execution_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["creator_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["recommendation_id"], ["creator_recommendations.id"], ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_evidence_records_creator_id", "evidence_records", ["creator_id"])
    op.create_index("ix_evidence_records_evidence_type", "evidence_records", ["evidence_type"])
    op.create_index("ix_evidence_records_recommendation_id", "evidence_records", ["recommendation_id"])
    op.create_index("ix_evidence_recommendation", "evidence_records", ["recommendation_id"])
    op.create_index("ix_evidence_creator_type", "evidence_records", ["creator_id", "evidence_type"])
    op.create_index("ix_evidence_expiry", "evidence_records", ["expires_at"])

    # --- evidence_completeness_logs ---
    op.create_table(
        "evidence_completeness_logs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("creator_id", sa.Integer(), nullable=False),
        sa.Column("recommendation_id", sa.Integer(), nullable=True),
        sa.Column("total_required", sa.Integer(), nullable=False),
        sa.Column("total_present", sa.Integer(), nullable=False),
        sa.Column("missing_types", postgresql.JSON, nullable=True),
        sa.Column("completeness_score", sa.Float(), nullable=False),
        sa.Column("is_sufficient", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("pipeline_execution_id", sa.Integer(), nullable=True),
        sa.Column("computed_at", sa.DateTime(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["creator_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["recommendation_id"], ["creator_recommendations.id"], ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_evidence_completeness_logs_creator_id", "evidence_completeness_logs", ["creator_id"])
    op.create_index("ix_evidence_completeness_logs_recommendation_id", "evidence_completeness_logs", ["recommendation_id"])
    op.create_index("ix_comp_log_recommendation", "evidence_completeness_logs", ["recommendation_id"])


def downgrade() -> None:
    op.drop_table("evidence_completeness_logs")
    op.drop_table("evidence_records")
    op.drop_table("prediction_records")
    op.drop_table("pipeline_executions")
    op.drop_table("feature_lineage_records")
    op.drop_table("feature_store_records")
