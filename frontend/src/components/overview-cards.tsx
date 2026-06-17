type Props = {
  subscribers: number;
  videos: number;
  views: number;
};

export default function OverviewCards({
  subscribers,
  videos,
  views,
}: Props) {
  return (
    <div className="grid grid-cols-3 gap-4">
      <div className="border rounded-xl p-4">
        <h2>Subscribers</h2>
        <p className="text-2xl font-bold">
          {subscribers}
        </p>
      </div>

      <div className="border rounded-xl p-4">
        <h2>Videos</h2>
        <p className="text-2xl font-bold">
          {videos}
        </p>
      </div>

      <div className="border rounded-xl p-4">
        <h2>Views</h2>
        <p className="text-2xl font-bold">
          {views}
        </p>
      </div>
    </div>
  );
}