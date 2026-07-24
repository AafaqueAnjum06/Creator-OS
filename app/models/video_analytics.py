from sqlalchemy import BigInteger
from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column
from sqlalchemy.orm import relationship

from app.models.base import Base


class VideoAnalytics(Base):
    __tablename__ = "video_analytics"

    id: Mapped[int] = mapped_column(primary_key=True)

    views: Mapped[int] = mapped_column(
        BigInteger,
        default=0
    )

    likes: Mapped[int] = mapped_column(
        BigInteger,
        default=0
    )

    comments: Mapped[int] = mapped_column(
        BigInteger,
        default=0
    )

    video_id: Mapped[int] = mapped_column(
        ForeignKey("videos.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True
    )

    video = relationship(
        "Video",
        back_populates="analytics"
    )