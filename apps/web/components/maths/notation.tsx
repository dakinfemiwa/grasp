import { expressionPieces, type Piece, prosePieces } from "@/lib/notation";
import { cn } from "@/lib/utils";

function Pieces({ pieces }: { pieces: Piece[] }) {
  return pieces.map((p, i) =>
    p.kind === "variable" ? (
      <var key={i} className="not-italic">{p.text}</var>
    ) : p.kind === "power" ? (
      // The hidden caret keeps the text correct when it is copied or read aloud.
      <span key={i}>
        <span className="sr-only">^</span>
        <sup className="text-[0.7em] leading-none">{p.text}</sup>
      </span>
    ) : (
      <span key={i}>{p.text}</span>
    ),
  );
}

/** An expression or equation on its own. With `equalsAt`, the = lines up with the other lines of working. */
export function Expression({ source, equalsAt, className }: { source: string; equalsAt?: number; className?: string }) {
  const sides = source.split("=");
  const aligned = equalsAt !== undefined && sides.length === 2;
  return (
    <span className={cn("font-heading break-words", className)}>
      {aligned ? (
        <>
          <span className="inline-block text-right" style={{ minWidth: `${equalsAt}em` }}>
            <Pieces pieces={expressionPieces(sides[0])} />
          </span>
          {" = "}
          <Pieces pieces={expressionPieces(sides[1])} />
        </>
      ) : (
        <Pieces pieces={expressionPieces(source)} />
      )}
    </span>
  );
}

/** Left-hand width (in em) that lines up the = signs, or undefined when a line is too long to bother. */
export function equalsPosition(lines: string[]): number | undefined {
  const longest = Math.max(...lines.filter((l) => l.includes("=")).map((l) => l.split("=")[0].trim().length), 0);
  return longest > 0 && longest <= 14 ? longest * 0.52 : undefined;
}

/** Prose with maths in it. */
export function MathText({ children }: { children: string }) {
  return <Pieces pieces={prosePieces(children)} />;
}
