type Video = {
  title: string;
  views: number;
  likes: number;
  comments: number;
};

type Props = {
  videos: Video[];
};

export default function TopVideos({
  videos,
}: Props) {
  return (
    <div className="border rounded-xl p-4">
      <h2 className="text-xl font-bold mb-4">
        Top Videos
      </h2>

      <div className="space-y-3">
        {videos.map((video, index) => (
          <div
            key={index}
            className="border rounded-lg p-3"
          >
            <h3 className="font-semibold">
              {video.title}
            </h3>

            <p>
              Views: {video.views}
            </p>

            <p>
              Likes: {video.likes}
            </p>

            <p>
              Comments: {video.comments}
            </p>
          </div>
        ))}
      </div>
    </div>
  );
}