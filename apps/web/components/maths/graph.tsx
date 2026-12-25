import { useId } from "react";

import type { Graph } from "@/lib/api";

const UNIT = 20; // viewBox units per grid square, the same on both axes

const signed = (n: number) => String(n).replace("-", "\u2212");
const between = ([lo, hi]: [number, number]) => Array.from({ length: hi - lo + 1 }, (_, i) => lo + i);

/**
 * Draws a curve the API has already worked out. The table underneath holds the same whole-number points,
 * so every question can be answered without the picture.
 */
export function GraphFigure({ graph }: { graph: Graph }) {
  const clip = useId();
  const [x0, x1] = graph.x_range;
  const [y0, y1] = graph.y_range;
  const px = (x: number) => (x - x0) * UNIT;
  const py = (y: number) => (y1 - y) * UNIT;
  const width = px(x1);
  const height = py(y0);
  const name = graph.label || "Graph";

  return (
    <figure className="min-w-0">
      {graph.label && <figcaption className="mb-1.5 text-sm font-medium">{graph.label}</figcaption>}
      <svg
        role="img"
        aria-label={`${name}: a curve on x and y axes. Its points are in the table that follows.`}
        viewBox={`-30 -24 ${width + 50} ${height + 48}`}
        className="block h-auto w-full rounded-md bg-surface"
      >
        <clipPath id={clip}>
          <rect width={width} height={height} />
        </clipPath>
        <g className="stroke-rule-strong" strokeWidth={0.75}>
          {between(graph.x_range).map((x) => (
            <line key={`x${x}`} x1={px(x)} x2={px(x)} y1={0} y2={height} />
          ))}
          {between(graph.y_range).map((y) => (
            <line key={`y${y}`} x1={0} x2={width} y1={py(y)} y2={py(y)} />
          ))}
        </g>
        <g className="stroke-muted" strokeWidth={1.25}>
          <line x1={0} x2={width} y1={py(0)} y2={py(0)} />
          <line x1={px(0)} x2={px(0)} y1={0} y2={height} />
        </g>
        <polyline
          points={graph.curve.map(([x, y]) => `${px(x)},${py(y)}`).join(" ")}
          clipPath={`url(#${clip})`}
          fill="none"
          className="stroke-ink"
          strokeWidth={2.5}
          strokeLinejoin="round"
        />
        {/* Outside the grid, so that a number never covers the curve and the curve never hides a minus sign. */}
        <g className="fill-ink font-sans" fontSize={12}>
          {between(graph.x_range)
            .filter((x) => x % 2 === 0)
            .map((x) => (
              <text key={x} x={px(x)} y={height + 16} textAnchor="middle">
                {signed(x)}
              </text>
            ))}
          {between(graph.y_range)
            .filter((y) => y % 2 === 0)
            .map((y) => (
              <text key={y} x={-6} y={py(y) + 4} textAnchor="end">
                {signed(y)}
              </text>
            ))}
          <text x={width + 7} y={py(0) + 4} fontSize={14}>
            x
          </text>
          <text x={px(0)} y={-8} textAnchor="middle" fontSize={14}>
            y
          </text>
        </g>
      </svg>
      <details className="mt-1.5 text-sm">
        <summary className="flex min-h-6 w-fit items-center text-muted underline underline-offset-4 hover:text-ink pointer-coarse:min-h-11">
          {graph.label ? `${graph.label} as a table` : "Show as a table"}
        </summary>
        <table className="mt-2 w-full max-w-48 text-left tabular-nums">
          <caption className="sr-only">Whole-number points on {graph.label || "the graph"}</caption>
          <thead>
            <tr className="border-b border-rule-strong">
              <th scope="col" className="py-1 font-medium">x</th>
              <th scope="col" className="py-1 font-medium">y</th>
            </tr>
          </thead>
          <tbody>
            {graph.table.map(([x, y]) => (
              <tr key={x} className="border-b border-rule">
                <td className="py-1">{signed(x)}</td>
                <td className="py-1">{signed(y)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </figure>
  );
}

/** The diagrams of one question: a single graph, or several to choose between. */
export function QuestionGraphs({ graphs }: { graphs: Graph[] }) {
  if (graphs.length === 0) return null;
  return graphs.length === 1 ? (
    <div className="mt-6 max-w-md">
      <GraphFigure graph={graphs[0]} />
    </div>
  ) : (
    <div className="mt-6 grid items-start gap-x-5 gap-y-6 sm:grid-cols-2">
      {graphs.map((g) => (
        <GraphFigure key={g.label} graph={g} />
      ))}
    </div>
  );
}
