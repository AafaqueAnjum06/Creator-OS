from sqlalchemy.orm import Session

from app.models.creator_dna import CreatorDNA


class CreatorDNARepository:

    @staticmethod
    def get_by_user_id(
        db: Session,
        user_id: int,
    ) -> CreatorDNA | None:
        return (
            db.query(CreatorDNA)
            .filter(CreatorDNA.creator_id == user_id)
            .first()
        )

    @staticmethod
    def upsert(
        db: Session,
        *,
        user_id: int,
        dna_data: dict,
        version: int = 1,
    ) -> CreatorDNA:
        existing = CreatorDNARepository.get_by_user_id(db, user_id)
        if existing:
            existing.dna_data = dna_data
            existing.version = version
            db.flush()
            db.refresh(existing)
            return existing

        dna = CreatorDNA(
            creator_id=user_id,
            dna_data=dna_data,
            version=version,
        )
        db.add(dna)
        db.flush()
        db.refresh(dna)
        return dna
