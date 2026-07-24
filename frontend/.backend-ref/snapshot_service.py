from sqlalchemy.orm import Session

from app.repositories.snapshot_repository import (
    SnapshotRepository
)


class SnapshotService:

    @staticmethod
    def create_if_changed(
        db: Session,
        *,
        video_id: int,
        views: int,
        likes: int,
        comments: int
    ):

        latest = (
            SnapshotRepository.get_latest_by_video_id(
                db,
                video_id
            )
        )

        if latest:

            if (
                latest.views == views
                and latest.likes == likes
                and latest.comments == comments
            ):
                return None

        return SnapshotRepository.create(
            db=db,
            video_id=video_id,
            views=views,
            likes=likes,
            comments=comments
        )