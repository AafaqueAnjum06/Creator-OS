import pytest
from unittest.mock import patch, MagicMock
from app.services.youtube_service import YouTubeService


def test_get_video_statistics_batch():
    """Test fetching video statistics for a batch of IDs."""
    mock_response = {
        "items": [
            {"id": "vid_1", "statistics": {"viewCount": "100", "likeCount": "10", "commentCount": "5"}},
            {"id": "vid_2", "statistics": {"viewCount": "200", "likeCount": "20", "commentCount": "10"}},
        ]
    }

    with patch(
        "app.services.youtube_service.YouTubeService.build_client"
    ) as mock_build:
        mock_youtube = MagicMock()
        mock_build.return_value = mock_youtube
        mock_youtube.videos().list().execute.return_value = mock_response

        result = YouTubeService.get_video_statistics("test_token", ["vid_1", "vid_2"])
        assert len(result["items"]) == 2


def test_get_all_video_statistics_splits_into_batches():
    """Test that statistics are properly batched when > 50 IDs."""
    video_ids = [f"vid_{i}" for i in range(100)]

    with patch.object(
        YouTubeService,
        "get_video_statistics",
        side_effect=[
            {"items": [{"id": f"vid_{i}"} for i in range(50)]},
            {"items": [{"id": f"vid_{i}"} for i in range(50, 100)]},
        ]
    ):
        items = YouTubeService.get_all_video_statistics("test_token", video_ids)
        assert len(items) == 100