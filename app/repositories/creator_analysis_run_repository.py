from sqlalchemy.orm import Session

from app.models.creator_analysis_run import CreatorAnalysisRun


class CreatorAnalysisRunRepository:

    @staticmethod
    def create(
        db: Session,
        *,
        user_id: int,
        provider: str,
        model: str,
        analysis_type: str = "full",
        videos_analyzed: int = 0,
        insights_count: int = 0,
        recommendations_count: int = 0,
        summary: str | None = None,
    ) -> CreatorAnalysisRun:

        run = CreatorAnalysisRun(
            user_id=user_id,
            provider=provider,
            model=model,
            analysis_type=analysis_type,
            videos_analyzed=videos_analyzed,
            insights_count=insights_count,
            recommendations_count=recommendations_count,
            summary=summary,
        )

        db.add(run)
        db.flush()
        db.refresh(run)

        return run

    @staticmethod
    def get_by_user_id(
        db: Session,
        user_id: int,
        limit: int = 20,
    ) -> list[CreatorAnalysisRun]:

        return (
            db.query(CreatorAnalysisRun)
            .filter(CreatorAnalysisRun.user_id == user_id)
            .order_by(CreatorAnalysisRun.created_at.desc(), CreatorAnalysisRun.id.desc())
            .limit(limit)
            .all()
        )

    @staticmethod
    def delete_by_user_id(
        db: Session,
        user_id: int,
    ):
        db.query(CreatorAnalysisRun).filter(
            CreatorAnalysisRun.user_id == user_id
        ).delete()
        db.flush()
