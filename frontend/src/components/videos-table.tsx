type Video = {
  title: string;
  views: number;
  likes: number;
  comments: number;
};

type Props = {
  videos: Video[];
};

export default function VideosTable({
  videos,
}: Props) {
  return (
    <div className="border rounded-xl p-4">
      <h2 className="text-xl font-bold mb-4">
        All Videos
      </h2>

      <table className="w-full">
        <thead>
          <tr>
            <th>Title</th>
            <th>Views</th>
            <th>Likes</th>
            <th>Comments</th>
          </tr>
        </thead>

        <tbody>
          {videos.map((video, index) => (
            <tr key={index}>
              <td>{video.title}</td>
              <td>{video.views}</td>
              <td>{video.likes}</td>
              <td>{video.comments}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}