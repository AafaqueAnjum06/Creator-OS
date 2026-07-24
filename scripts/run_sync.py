"""
Run SuperSync for a demo user.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.database import SessionLocal
from app.models.user import User
from app.models.channel import Channel
from app.services.super_sync_orchestrator import SuperSyncOrchestrator


def main():
    email = sys.argv[1] if len(sys.argv) > 1 else "aafaqueanjum9794@gmail.com"
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == email).first()
        if not user:
            print(f"User not found: {email}")
            return

        channel = db.query(Channel).filter(
            Channel.user_id == user.id, Channel.is_demo == True,
        ).first()
        if not channel:
            print("Demo channel not found")
            return

        print(f"User: {user.email} (id={user.id})")
        print(f"Channel: {channel.title} (id={channel.id})")

        from app.repositories.background_job_repository import BackgroundJobRepository
        job = BackgroundJobRepository.create(
            db,
            user_id=user.id,
            job_type="full_creator_sync",
        )
        db.flush()
        job_id = job.id
        print(f"Job id: {job_id}")

        print("Running SuperSync...")
        result = SuperSyncOrchestrator.run_full_creator_sync(
            db=db,
            user_id=user.id,
            channel_id=channel.id,
            job_id=job_id,
        )
        print(f"\nResult status: {result.get('status')}")
        for k, v in result.items():
            if k not in ("analysis_result",):
                print(f"  {k}: {v}")

    finally:
        db.close()


if __name__ == "__main__":
    main()
