from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.creator_memory import CreatorMemory
from app.utils.memory_hash import compute_memory_hash


class CreatorMemoryRepository:

    @staticmethod
    def get_by_id(
        db: Session,
        memory_id: int,
    ) -> CreatorMemory | None:
        return (
            db.query(CreatorMemory)
            .filter(CreatorMemory.id == memory_id)
            .first()
        )

    @staticmethod
    def get_by_user_id(
        db: Session,
        user_id: int,
        limit: int = 100,
    ) -> list[CreatorMemory]:
        return (
            db.query(CreatorMemory)
            .filter(CreatorMemory.user_id == user_id)
            .order_by(CreatorMemory.importance_score.desc(), CreatorMemory.created_at.desc())
            .limit(limit)
            .all()
        )

    @staticmethod
    def get_by_user_and_type(
        db: Session,
        user_id: int,
        memory_type: str,
        limit: int = 50,
    ) -> list[CreatorMemory]:
        return (
            db.query(CreatorMemory)
            .filter(
                CreatorMemory.user_id == user_id,
                CreatorMemory.memory_type == memory_type,
            )
            .order_by(CreatorMemory.importance_score.desc(), CreatorMemory.created_at.desc())
            .limit(limit)
            .all()
        )

    @staticmethod
    def get_important(
        db: Session,
        user_id: int,
        min_importance: float = 0.6,
        limit: int = 20,
    ) -> list[CreatorMemory]:
        return (
            db.query(CreatorMemory)
            .filter(
                CreatorMemory.user_id == user_id,
                CreatorMemory.importance_score >= min_importance,
            )
            .order_by(CreatorMemory.importance_score.desc())
            .limit(limit)
            .all()
        )

    @staticmethod
    def get_by_source(
        db: Session,
        user_id: int,
        source: str,
        limit: int = 50,
    ) -> list[CreatorMemory]:
        return (
            db.query(CreatorMemory)
            .filter(
                CreatorMemory.user_id == user_id,
                CreatorMemory.source == source,
            )
            .order_by(CreatorMemory.created_at.desc())
            .limit(limit)
            .all()
        )

    @staticmethod
    def create(
        db: Session,
        *,
        user_id: int,
        memory_type: str,
        title: str,
        content: str,
        importance_score: float = 0.5,
        source: str | None = None,
        memory_hash: str = "",
    ) -> CreatorMemory:
        if not memory_hash:
            memory_hash = compute_memory_hash(content, memory_type)
        memory = CreatorMemory(
            user_id=user_id,
            memory_type=memory_type,
            title=title,
            content=content,
            importance_score=importance_score,
            source=source,
            memory_hash=memory_hash,
        )
        db.add(memory)
        db.flush()
        db.refresh(memory)
        return memory

    @staticmethod
    def get_by_memory_hash(
        db: Session,
        user_id: int,
        memory_hash: str,
    ) -> CreatorMemory | None:
        return (
            db.query(CreatorMemory)
            .filter(
                CreatorMemory.user_id == user_id,
                CreatorMemory.memory_hash == memory_hash,
            )
            .first()
        )

    @staticmethod
    def update(
        db: Session,
        memory: CreatorMemory,
        *,
        title: str | None = None,
        content: str | None = None,
        importance_score: float | None = None,
        memory_hash: str | None = None,
    ) -> CreatorMemory:
        if title is not None:
            memory.title = title
        if content is not None:
            memory.content = content
        if importance_score is not None:
            memory.importance_score = importance_score
        if memory_hash is not None:
            memory.memory_hash = memory_hash
        memory.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
        db.flush()
        db.refresh(memory)
        return memory

    @staticmethod
    def delete(
        db: Session,
        memory: CreatorMemory,
    ):
        db.delete(memory)
        db.flush()

    @staticmethod
    def delete_by_user_id(
        db: Session,
        user_id: int,
    ):
        db.query(CreatorMemory).filter(
            CreatorMemory.user_id == user_id
        ).delete()
        db.flush()

    @staticmethod
    def count_by_user_and_type(
        db: Session,
        user_id: int,
        memory_type: str,
    ) -> int:
        return (
            db.query(CreatorMemory)
            .filter(
                CreatorMemory.user_id == user_id,
                CreatorMemory.memory_type == memory_type,
            )
            .count()
        )

    @staticmethod
    def find_similar(
        db: Session,
        user_id: int,
        content: str,
        threshold: float = 0.8,
    ) -> CreatorMemory | None:
        memories = (
            db.query(CreatorMemory)
            .filter(CreatorMemory.user_id == user_id)
            .all()
        )
        for mem in memories:
            if _text_similarity(mem.content, content) >= threshold:
                return mem
        return None


def _text_similarity(a: str, b: str) -> float:
    words_a = set(a.lower().split())
    words_b = set(b.lower().split())
    if not words_a or not words_b:
        return 0.0
    intersection = words_a & words_b
    union = words_a | words_b
    return len(intersection) / max(len(union), 1)
