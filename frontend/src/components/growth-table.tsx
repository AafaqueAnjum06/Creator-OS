type Growth = {
  title: string;
  view_growth: number;
  like_growth: number;
  comment_growth: number;
};

type Props = {
  growth: Growth[];
};

export default function GrowthTable({
  growth,
}: Props) {
  return (
    <div className="border rounded-xl p-4">
      <h2 className="text-xl font-bold mb-4">
        Growth
      </h2>

      <table className="w-full">
        <thead>
          <tr>
            <th>Video</th>
            <th>Views</th>
            <th>Likes</th>
            <th>Comments</th>
          </tr>
        </thead>

        <tbody>
          {growth.map((item, index) => (
            <tr key={index}>
              <td>{item.title}</td>
              <td>{item.view_growth}</td>
              <td>{item.like_growth}</td>
              <td>{item.comment_growth}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}