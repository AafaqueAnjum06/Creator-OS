import pytest
from unittest.mock import patch, MagicMock
from app.services.youtube_service import YouTubeService


def test_get_all_videos_from_playlist_pagination():
    """Test that pagination collects all pages of videos."""
    page1 = {
        "items": [{"snippet": {"title": "Video 1"}}],
        "nextPageToken": "page2",
    }
    page2 = {
        "items": [{"snippet": {"title": "Video 2"}}],
    }

    with patch.object(
        YouTubeService,
        "get_videos_from_playlist",
        side_effect=[page1, page2]
    ):
        items = YouTubeService.get_all_videos_from_playlist(
            "test_token", "playlist_123"
        )

    assert len(items) == 2


def test_get_all_video_statistics_batching():
    """Test that video statistics are batched in groups of 50."""
    video_ids = [f"vid_{i}" for i in range(75)]

    batch1_response = {
        "items": [{"id": f"vid_{i}", "statistics": {"viewCount": "100"}}
                   for i in range(50)]
    }
    batch2_response = {
        "items": [{"id": f"vid_{i}", "statistics": {"viewCount": "200"}}
                   for i in range(50, 75)]
    }

    with patch.object(
        YouTubeService,
        "get_video_statistics",
        side_effect=[batch1_response, batch2_response]
    ):
        items = YouTubeService.get_all_video_statistics(
            "test_token", video_ids
        )

    assert len(items) == 75