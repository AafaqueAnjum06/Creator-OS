from app.repositories.channel_repository import (
    ChannelRepository
)

from app.repositories.video_repository import (
    VideoRepository
)

from app.repositories.analytics_repository import (
    AnalyticsRepository
)


class DashboardService:

    @staticmethod
    def get_dashboard(
        db,
        user_id: int
    ):

        channel = (
            ChannelRepository.get_by_user_id(
                db,
                user_id
            )
        )

        if not channel:
            return {
                "message": "No channel connected"
            }

        videos = (
            VideoRepository.get_by_channel_id(
                db,
                channel.id
            )
        )

        total_views = 0
        total_likes = 0
        total_comments = 0

        top_video = None
        top_views = -1

        for video in videos:

            analytics = (
                AnalyticsRepository.get_by_video_id(
                    db,
                    video.id
                )
            )

            if not analytics:
                continue

            total_views += analytics.views
            total_likes += analytics.likes
            total_comments += analytics.comments

            if analytics.views > top_views:

                top_views = analytics.views

                top_video = {
                    "title": video.title,
                    "views": analytics.views
                }

        return {
            "channel": {
                "title": channel.title,
                "subscribers":
                    channel.subscriber_count,
                "videos":
                    channel.video_count,
                "views":
                    channel.view_count
            },

            "totals": {
                "views": total_views,
                "likes": total_likes,
                "comments": total_comments
            },

            "top_video": top_video
        }