const families = [
  { title: "Quadratic models", detail: "Find the dimensions of a rectangle from its area", spec: "2.3" },
  { title: "Straight-line models", detail: "Build a line from two data points, predict, judge reliability", spec: "3.1" },
  { title: "Trigonometric models", detail: "Height of a point on a rotating wheel", spec: "5.9" },
];

export function PracticePanel() {
  return (
    <ul className="mt-10 grid gap-x-8 gap-y-6 border-t border-rule pt-6 sm:grid-cols-3">
      {families.map((f) => (
        <li key={f.title}>
          <p className="font-medium">{f.title}</p>
          <p className="mt-1 text-sm leading-6 text-muted">{f.detail}</p>
          <p className="mt-1 text-xs text-muted">Edexcel 9MA0 spec {f.spec}</p>
        </li>
      ))}
    </ul>
  );
}
