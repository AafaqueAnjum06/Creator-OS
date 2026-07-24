import pytest
from unittest.mock import patch, MagicMock
from app.services.youtube_service import YouTubeService


def test_get_uploads_playlist_id():
    """Test extracting uploads playlist ID from channel response."""
    mock_response = {
        "items": [{
            "contentDetails": {
                "relatedPlaylists": {
                    "uploads": "UU_test_playlist"
                }
            }
        }]
    }

    with patch.object(
        YouTubeService,
        "get_my_channel",
        return_value=None
    ):
        with patch(
            "app.services.youtube_service.YouTubeService.build_client"
        ) as mock_build:
            mock_youtube = MagicMock()
            mock_build.return_value = mock_youtube
            mock_youtube.channels().list().execute.return_value = mock_response

            result = YouTubeService.get_uploads_playlist_id("test_token")
            assert result == "UU_test_playlist"
