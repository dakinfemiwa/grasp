// Typesets the plain-text maths used by the API ("4(x - 9) = -72", "6x^2") and by students.
// Presentation only: nothing here decides whether an answer is readable or right. The backend does.

export type Piece = { kind: "text" | "variable" | "power"; text: string };

const MINUS = "\u2212";

function split(text: string, pattern: RegExp, classify: (m: RegExpMatchArray) => Piece): Piece[] {
  const pieces: Piece[] = [];
  let end = 0;
  for (const m of text.matchAll(pattern)) {
    if (m.index > end) pieces.push({ kind: "text", text: text.slice(end, m.index) });
    pieces.push(classify(m));
    end = m.index + m[0].length;
  }
  if (end < text.length) pieces.push({ kind: "text", text: text.slice(end) });
  return pieces;
}

const unwrap = (power: string) => power.replace(/^\((.*)\)$/, "$1");

/** One expression or equation, such as a line of working. Every letter is a variable except function names and "and"/"or". */
export function expressionPieces(source: string): Piece[] {
  const text = source
    .trim()
    .replace(/\*\*/g, "^")
    .replace(/\*/g, "×")
    .replace(/[-–]/g, MINUS)
    .replace(/²/g, "^2")
    .replace(/³/g, "^3")
    .replace(/⁴/g, "^4")
    .replace(/\s*([=×÷])\s*/g, " $1 ")
    .replace(/([\p{L}\d)])\s*([+\u2212])\s*/gu, "$1 $2 ")
    .trim();
  return split(text, /\^(\u2212?\d+|[a-z]|\([^()]*\))|(sin|cos|tan|log|ln|and|or)|([a-z])/gi, (m) =>
    m[1]
      ? { kind: "power", text: unwrap(m[1]) }
      : m[2]
        ? { kind: "text", text: m[2] }
        : { kind: "variable", text: m[3] },
  );
}

// Letters that are variables inside a sentence. "a", "m" and "d" are also words or units, so they need context.
const IN_PROSE = new RegExp(
  [
    String.raw`(?<=[\p{L}\d)])\^(\u2212?\d+|[a-z]|\([^()]*\))`,
    String.raw`((?<!\p{L})(?:dy/dx|dx|kt|mx(?= \+)|n(?=th\b)|m(?= =)|(?<=, )m$|a(?= [+=])|d(?= =)|(?<=\))d|(?<!/)[xynthc])(?!\p{L}))`,
    String.raw`((?<!\p{L})n(?=th\b))`,
  ].join("|"),
  "gu",
);

/** A sentence that contains maths, such as a question or a worked step. */
export function prosePieces(source: string): Piece[] {
  const text = source
    // Keep a number and its unit on one line.
    .replace(/(\d) (?=(?:cm|km|m|GB|miles|minutes|seconds)(?!\p{L}))/gu, "$1\u00a0")
    // Keep "x = 4" together too.
    .replace(/(?<!\p{L})([a-z]) = (?=-?\d)/gu, "$1\u00a0=\u00a0")
    .replace(/ - /g, ` ${MINUS} `)
    .replace(/(^|[\s(=^])-(?=[\d(]|[a-z](?!\p{L}))/gu, `$1${MINUS}`);
  return split(text, IN_PROSE, (m) =>
    m[1] ? { kind: "power", text: unwrap(m[1]) } : { kind: "variable", text: m[2] ?? m[3] },
  );
}
