from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from app.utils.retry import retry_with_backoff
from app.core.logger import logger


class YouTubeService:

    @staticmethod
    def build_client(access_token: str):

        credentials = Credentials(
            token=access_token
        )

        return build(
            "youtube",
            "v3",
            credentials=credentials
        )

    @staticmethod
    @retry_with_backoff(
        max_retries=3,
        exceptions=(HttpError, Exception)
    )
    def get_my_channel(access_token: str):

        youtube = YouTubeService.build_client(
            access_token
        )

        try:
            response = (
                youtube.channels()
                .list(
                    part="snippet,statistics",
                    mine=True
                )
                .execute()
            )
            return response
        finally:
            youtube.close()
    
    @staticmethod
    @retry_with_backoff(
        max_retries=3,
        exceptions=(HttpError, Exception)
    )
    def get_uploads_playlist_id(
        access_token: str,
        channel_id: str | None = None,
    ):

        youtube = YouTubeService.build_client(
            access_token
        )

        try:
            if channel_id:
                response = (
                    youtube.channels()
                    .list(
                        part="contentDetails",
                        id=channel_id,
                    )
                    .execute()
                )
            else:
                response = (
                    youtube.channels()
                    .list(
                        part="contentDetails",
                        mine=True,
                    )
                    .execute()
                )

            return (
                response["items"][0]
                ["contentDetails"]
                ["relatedPlaylists"]
                ["uploads"]
            )
        finally:
            youtube.close()
    
    @staticmethod
    @retry_with_backoff(
        max_retries=3,
        exceptions=(HttpError, Exception)
    )
    def get_videos_from_playlist(
        access_token: str,
        playlist_id: str,
        page_token: str | None = None
    ):
        """
        Fetch a single page of videos from a playlist.
        Use get_all_videos_from_playlist for full pagination.
        """

        youtube = YouTubeService.build_client(
            access_token
        )

        try:
            request = youtube.playlistItems().list(
                part="snippet",
                playlistId=playlist_id,
                maxResults=50,
                pageToken=page_token
            )

            response = request.execute()
            return response
        finally:
            youtube.close()

    @staticmethod
    def get_all_videos_from_playlist(
        access_token: str,
        playlist_id: str
    ) -> list:
        """
        Fetch ALL videos from a playlist using pagination.
        Returns a list of items (not the raw API response).
        """

        all_items = []
        next_page_token = None

        while True:
            response = YouTubeService.get_videos_from_playlist(
                access_token,
                playlist_id,
                page_token=next_page_token
            )

            items = response.get("items", [])
            all_items.extend(items)

            next_page_token = response.get("nextPageToken")

            if not next_page_token:
                break

            logger.info(
                "Playlist pagination: fetched %d items, continuing...",
                len(all_items)
            )

        logger.info(
            "Playlist fetch complete: total_items=%d",
            len(all_items)
        )

        return all_items
    
    @staticmethod
    @retry_with_backoff(
        max_retries=3,
        exceptions=(HttpError, Exception)
    )
    def get_video_statistics(
        access_token: str,
        video_ids: list[str]
    ):
        """
        Fetch statistics and content details for a batch of video IDs (max 50).
        Use get_all_video_statistics for batching > 50 IDs.
        """

        youtube = YouTubeService.build_client(
            access_token
        )

        try:
            response = (
                youtube.videos()
                .list(
                    part="statistics,contentDetails",
                    id=",".join(video_ids)
                )
                .execute()
            )
            return response
        finally:
            youtube.close()

    @staticmethod
    def get_all_video_statistics(
        access_token: str,
        video_ids: list[str]
    ) -> list:
        """
        Fetch statistics for all video IDs, batching in groups of 50.
        Returns a flat list of items from all batches.
        """

        BATCH_SIZE = 50
        all_items = []

        for i in range(0, len(video_ids), BATCH_SIZE):
            batch = video_ids[i:i + BATCH_SIZE]

            response = YouTubeService.get_video_statistics(
                access_token,
                batch
            )

            items = response.get("items", [])
            all_items.extend(items)

            logger.info(
                "Statistics batch %d/%d: fetched %d items",
                i // BATCH_SIZE + 1,
                (len(video_ids) + BATCH_SIZE - 1) // BATCH_SIZE,
                len(items)
            )

        logger.info(
            "Statistics fetch complete: total_items=%d",
            len(all_items)
        )

        return all_items
