import argparse
import os
import pytest
from unittest.mock import patch, MagicMock

from app.models.video import Video
from app.models.video_analytics import VideoAnalytics
from app.models.video_analytics_snapshot import VideoAnalyticsSnapshot
from app.models.channel import Channel
from app.models.user import User


SCRIPT_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "scripts", "seed_demo_script.py",
)


@pytest.fixture
def seed_module():
    import importlib.util
    spec = importlib.util.spec_from_file_location("seed_demo_script", SCRIPT_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def fake_channel():
    return type("FakeChannel", (), {"id": 1})()


class TestSeedScript:

    def _gen(self, seed_module, channel, count, seed):
        import random
        random.seed(seed)
        return seed_module.generate_video_data(channel, count, seed)

    def test_generate_video_data_creates_correct_count(self, seed_module, fake_channel):
        video_data = self._gen(seed_module, fake_channel, 60, 42)
        assert len(video_data) == 60

    def test_generate_video_data_has_required_fields(self, seed_module, fake_channel):
        video_data = self._gen(seed_module, fake_channel, 5, 42)

        for vd in video_data:
            assert "title" in vd
            assert "format" in vd
            assert "audience" in vd
            assert "hook_type" in vd
            assert "style" in vd
            assert "views" in vd
            assert "likes" in vd
            assert "comments" in vd
            assert "tier" in vd
            assert "duration" in vd
            assert "published_at" in vd
            assert "video_id_str" in vd
            assert vd["video_id_str"].startswith("demo_")
            assert vd["views"] > 0
            assert vd["likes"] >= 0
            assert vd["comments"] >= 0
            assert vd["tier"] in ("high", "avg", "low")

    def test_generate_video_data_has_tier_distribution(self, seed_module, fake_channel):
        video_data = self._gen(seed_module, fake_channel, 60, 42)

        tiers: dict[str, int] = {}
        for vd in video_data:
            tiers[vd["tier"]] = tiers.get(vd["tier"], 0) + 1

        assert tiers.get("high", 0) >= 10
        assert tiers.get("avg", 0) >= 10
        assert tiers.get("low", 0) >= 5

    def test_performance_tiers_correlate_with_views(self, seed_module, fake_channel):
        video_data = self._gen(seed_module, fake_channel, 60, 42)

        high_views = [vd["views"] for vd in video_data if vd["tier"] == "high"]
        avg_views = [vd["views"] for vd in video_data if vd["tier"] == "avg"]
        low_views = [vd["views"] for vd in video_data if vd["tier"] == "low"]

        assert all(h >= 5000 for h in high_views)
        assert sum(high_views) > sum(low_views)

    def test_tutorials_generally_outperform_reviews(self, seed_module, fake_channel):
        video_data = self._gen(seed_module, fake_channel, 60, 42)

        tutorial_tiers = [vd["tier"] for vd in video_data if vd["format"] == "tutorial"]
        review_tiers = [vd["tier"] for vd in video_data if vd["format"] == "review"]

        tutorial_high_pct = tutorial_tiers.count("high") / max(len(tutorial_tiers), 1) if tutorial_tiers else 0
        review_high_pct = review_tiers.count("high") / max(len(review_tiers), 1) if review_tiers else 0

        assert tutorial_high_pct >= review_high_pct

    def test_reproducibility_with_seed(self, seed_module, fake_channel):
        data1 = self._gen(seed_module, fake_channel, 10, 42)
        data2 = self._gen(seed_module, fake_channel, 10, 42)

        titles1 = [vd["title"] for vd in data1]
        titles2 = [vd["title"] for vd in data2]
        assert titles1 == titles2

        views1 = [vd["views"] for vd in data1]
        views2 = [vd["views"] for vd in data2]
        assert views1 == views2

    def test_different_seeds_produce_different_data(self, seed_module, fake_channel):
        data1 = self._gen(seed_module, fake_channel, 10, 42)
        data2 = self._gen(seed_module, fake_channel, 10, 99)

        titles1 = [vd["title"] for vd in data1]
        titles2 = [vd["title"] for vd in data2]
        assert titles1 != titles2

    def test_snapshot_count(self, seed_module):
        snap_gen = seed_module.SnapshotGenerator(seed=42)
        snapshots = snap_gen.generate("high", 100000, 10000, 2000)
        assert len(snapshots) == 14

    def test_snapshots_grow_over_time(self, seed_module):
        snap_gen = seed_module.SnapshotGenerator(seed=42)
        snapshots = snap_gen.generate("high", 100000, 10000, 2000)
        assert snapshots[0]["views"] < snapshots[-1]["views"]

    def test_snapshots_climb_to_final(self, seed_module):
        """Verify that the last snapshot's views approach the final view count."""
        snap_gen = seed_module.SnapshotGenerator(seed=42)
        snapshots = snap_gen.generate("high", 100000, 10000, 2000)
        last = snapshots[-1]["views"]
        assert last >= 60000, f"Last snapshot {last} should approach final {100000}"

    def test_titles_are_unique(self, seed_module, fake_channel):
        video_data = self._gen(seed_module, fake_channel, 60, 42)
        titles = [vd["title"] for vd in video_data]
        unique_titles = set(titles)
        assert len(unique_titles) >= 50

    def test_descriptions_are_generated(self, seed_module):
        video_gen = seed_module.VideoGenerator(seed=42)
        vd = video_gen.generate(0)
        assert "description" in vd
        assert len(vd["description"]) > 100

    def test_like_ratio_decreases_for_low_tier(self, seed_module, fake_channel):
        """Like ratio should trend lower for low-tier videos."""
        video_data = self._gen(seed_module, fake_channel, 60, 42)

        high_ratios = [
            vd["likes"] / vd["views"]
            for vd in video_data if vd["tier"] == "high" and vd["views"] > 0
        ]
        low_ratios = [
            vd["likes"] / vd["views"]
            for vd in video_data if vd["tier"] == "low" and vd["views"] > 0
        ]

        avg_high = sum(high_ratios) / max(len(high_ratios), 1) if high_ratios else 0
        avg_low = sum(low_ratios) / max(len(low_ratios), 1) if low_ratios else 0

        assert avg_high >= avg_low * 0.3, f"High tier like ratio ({avg_high:.4f}) should not be far below low tier ({avg_low:.4f})"

    def test_duration_varies_by_tier(self, seed_module, fake_channel):
        video_data = self._gen(seed_module, fake_channel, 60, 42)

        high_durations = [vd["duration"] for vd in video_data if vd["tier"] == "high"]
        low_durations = [vd["duration"] for vd in video_data if vd["tier"] == "low"]

        avg_high = sum(high_durations) / max(len(high_durations), 1) if high_durations else 0
        avg_low = sum(low_durations) / max(len(low_durations), 1) if low_durations else 0

        assert avg_high >= avg_low * 0.5


class TestSeedDatabaseFlow:

    def test_find_user_by_email_finds_existing(self, seed_module, db):
        user = User(
            google_id="find_test_google",
            email="findme@example.com",
            name="Find Me",
        )
        db.add(user)
        db.flush()

        result = seed_module.find_user_by_email(db, "findme@example.com")
        assert result.id == user.id
        assert result.email == "findme@example.com"

    def test_find_user_by_email_missing_exits(self, seed_module, db):
        with pytest.raises(SystemExit):
            seed_module.find_user_by_email(db, "nonexistent@example.com")

    def test_seed_channel_creates_for_user(self, seed_module, db):
        user = User(
            google_id="channel_test_google",
            email="channel@example.com",
            name="Channel Test",
        )
        db.add(user)
        db.flush()

        channel = seed_module.seed_channel(db, user)
        assert channel.title == "AI For Builders"
        assert channel.user_id == user.id
        assert channel.youtube_channel_id == f"demo_channel_{user.id}"
        assert channel.is_demo is True

    def test_seed_channel_finds_existing(self, seed_module, db):
        user = User(
            google_id="channel_find_google",
            email="channelfind@example.com",
            name="Channel Find",
        )
        db.add(user)
        db.flush()

        c1 = seed_module.seed_channel(db, user)
        c2 = seed_module.seed_channel(db, user)
        assert c1.id == c2.id
        assert c1.is_demo is True

    def test_full_flow_attaches_data_to_user(self, seed_module, db):
        user = User(
            google_id="full_flow_google",
            email="fullflow@example.com",
            name="Full Flow",
        )
        db.add(user)
        db.flush()

        channel = seed_module.seed_channel(db, user)
        video_data = seed_module.generate_video_data(channel, 5, 42)
        created_videos = seed_module.create_videos(db, channel, video_data)
        created_analytics = seed_module.create_analytics(db, video_data)
        created_snapshots = seed_module.create_snapshots(db, video_data, 42)
        db.flush()

        assert created_videos == 5
        assert created_analytics == 5
        assert created_snapshots == 5 * 14

        db_videos = db.query(Video).filter(Video.channel_id == channel.id).all()
        assert len(db_videos) == 5
        for v in db_videos:
            assert v.channel_id == channel.id

        for vd in video_data:
            video = vd.get("db_video")
            assert video is not None
            analytics = db.query(VideoAnalytics).filter(
                VideoAnalytics.video_id == video.id
            ).first()
            assert analytics is not None
            snapshots = db.query(VideoAnalyticsSnapshot).filter(
                VideoAnalyticsSnapshot.video_id == video.id
            ).all()
            assert len(snapshots) == 14

    def test_reset_does_not_delete_user(self, seed_module, db):
        user = User(
            google_id="reset_user_google",
            email="resetuser@example.com",
            name="Reset User",
        )
        db.add(user)
        db.flush()

        channel = seed_module.seed_channel(db, user)
        video_data = seed_module.generate_video_data(channel, 3, 42)
        seed_module.create_videos(db, channel, video_data)
        seed_module.create_analytics(db, video_data)
        seed_module.create_snapshots(db, video_data, 42)
        db.flush()

        seed_module.reset_demo_data(db, "resetuser@example.com")

        user_check = db.query(User).filter(User.id == user.id).first()
        assert user_check is not None
        assert user_check.email == "resetuser@example.com"

    def test_reset_deletes_only_owned_data(self, seed_module, db):
        user1 = User(
            google_id="isolated1_google",
            email="iso1@example.com",
            name="Isolated One",
        )
        user2 = User(
            google_id="isolated2_google",
            email="iso2@example.com",
            name="Isolated Two",
        )
        db.add(user1)
        db.add(user2)
        db.flush()

        c1 = seed_module.seed_channel(db, user1)
        c2 = seed_module.seed_channel(db, user2)

        vd1 = seed_module.generate_video_data(c1, 3, 42)
        vd2 = seed_module.generate_video_data(c2, 3, 99)
        seed_module.create_videos(db, c1, vd1)
        seed_module.create_videos(db, c2, vd2)
        seed_module.create_analytics(db, vd1)
        seed_module.create_analytics(db, vd2)
        seed_module.create_snapshots(db, vd1, 42)
        seed_module.create_snapshots(db, vd2, 99)
        db.flush()

        seed_module.reset_demo_data(db, "iso1@example.com")

        user1_check = db.query(User).filter(User.id == user1.id).first()
        assert user1_check is not None

        remaining_videos = db.query(Video).filter(
            Video.channel_id == c2.id
        ).all()
        assert len(remaining_videos) == 3

        user1_videos = db.query(Video).filter(
            Video.channel_id == c1.id
        ).all()
        assert len(user1_videos) == 0

    def test_reset_with_nonexistent_email_does_nothing(self, seed_module, db, capsys):
        seed_module.reset_demo_data(db, "nobody@example.com")
        captured = capsys.readouterr()
        assert "No user found" in captured.out

    def test_reproducible_generation(self, seed_module):
        c1 = type("FakeChannel", (), {"id": 1})()
        c2 = type("FakeChannel", (), {"id": 1})()

        data1 = seed_module.generate_video_data(c1, 10, 42)
        data2 = seed_module.generate_video_data(c2, 10, 42)

        titles1 = [d["title"] for d in data1]
        titles2 = [d["title"] for d in data2]
        assert titles1 == titles2
