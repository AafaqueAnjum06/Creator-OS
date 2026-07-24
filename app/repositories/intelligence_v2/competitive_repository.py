from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.competitive_profile import CompetitiveProfile


class CompetitiveRepository:

    @staticmethod
    def upsert(
        db: Session,
        creator_id: int,
        name: str,
        niche: str,
        avg_views: float,
        avg_ctr: float,
        avg_retention: float,
        upload_frequency: float,
        total_subs: int,
        total_videos: int,
        total_views: int,
        topics: list[str],
        formats: list[str],
        hook_styles: list[str],
    ) -> CompetitiveProfile:
        record = db.query(CompetitiveProfile).filter(
            CompetitiveProfile.creator_id == creator_id,
        ).first()

        now = datetime.now(timezone.utc).replace(tzinfo=None)

        if record:
            record.name = name
            record.niche = niche
            record.avg_views = avg_views
            record.avg_ctr = avg_ctr
            record.avg_retention = avg_retention
            record.upload_frequency = upload_frequency
            record.total_subs = total_subs
            record.total_videos = total_videos
            record.total_views = total_views
            record.topics = topics
            record.formats = formats
            record.hook_styles = hook_styles
            record.computed_at = now
            record.updated_at = now
        else:
            record = CompetitiveProfile(
                creator_id=creator_id,
                name=name,
                niche=niche,
                avg_views=avg_views,
                avg_ctr=avg_ctr,
                avg_retention=avg_retention,
                upload_frequency=upload_frequency,
                total_subs=total_subs,
                total_videos=total_videos,
                total_views=total_views,
                topics=topics,
                formats=formats,
                hook_styles=hook_styles,
                computed_at=now,
            )
            db.add(record)

        db.flush()
        return record

    @staticmethod
    def get_by_creator_id(db: Session, creator_id: int) -> CompetitiveProfile | None:
        return db.query(CompetitiveProfile).filter(
            CompetitiveProfile.creator_id == creator_id,
        ).first()

    @staticmethod
    def get_all(db: Session) -> list[CompetitiveProfile]:
        return db.query(CompetitiveProfile).all()

    @staticmethod
    def delete(db: Session, creator_id: int) -> bool:
        record = db.query(CompetitiveProfile).filter(
            CompetitiveProfile.creator_id == creator_id,
        ).first()
        if record:
            db.delete(record)
            db.flush()
            return True
        return False
