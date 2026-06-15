from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build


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
    def get_my_channel(access_token: str):

        youtube = YouTubeService.build_client(
            access_token
        )

        response = (
            youtube.channels()
            .list(
                part="snippet,statistics",
                mine=True
            )
            .execute()
        )

        return response
    
    @staticmethod
    def get_uploads_playlist_id(
        access_token: str
    ):

        youtube = YouTubeService.build_client(
            access_token
        )

        response = (
            youtube.channels()
            .list(
                part="contentDetails",
                mine=True
            )
        .execute()
        )

        return (
            response["items"][0]
            ["contentDetails"]
            ["relatedPlaylists"]
            ["uploads"]
        )
    
    @staticmethod
    def get_videos_from_playlist(
        access_token: str,
        playlist_id: str
    ):

        youtube = YouTubeService.build_client(
            access_token
        )

        response = (
            youtube.playlistItems()
            .list(
                part="snippet",
                playlistId=playlist_id,
                maxResults=50
            )
            .execute()
        )

        return response
    
    @staticmethod
    def get_video_statistics(
        access_token: str,
        video_ids: list[str]
    ):

        youtube = YouTubeService.build_client(
            access_token
        )

        response = (
            youtube.videos()
            .list(
                part="statistics",
                id=",".join(video_ids)
            )
            .execute()
        )

        return response