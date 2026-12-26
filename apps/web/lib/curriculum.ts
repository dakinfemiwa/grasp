import type { TopicProgress } from "@/lib/api";

/**
 * Which area of mathematics each topic sits under in the catalogue, in display order.
 * Presentation only. Topics, titles, levels and descriptions all come from the API; a topic that is
 * not listed here still appears, under "Other topics". To add a topic to a domain, add its slug.
 */
const DOMAINS: { title: string; topics: string[] }[] = [
  { title: "Number", topics: ["percentages"] },
  {
    title: "Algebra",
    topics: [
      "expanding-brackets",
      "linear-equations",
      "factorising-quadratics",
      "quadratic-equations",
      "quadratic-graphs",
      "simultaneous-equations",
    ],
  },
  { title: "Geometry and trigonometry", topics: ["pythagoras-and-trigonometry"] },
  { title: "Mathematical modelling", topics: ["linear-models", "quadratic-models", "trigonometric-models"] },
  { title: "Calculus", topics: ["differentiation", "optimisation", "integration"] },
  { title: "Functions and series", topics: ["exponentials-and-logarithms", "sequences-and-series"] },
];

const DOMAIN_OF = new Map(DOMAINS.flatMap((d) => d.topics.map((slug) => [slug, d.title] as const)));
const OTHER = "Other topics";

/** Groups topics by domain, dropping empty domains. Within a domain the API's order is kept. */
export function groupByDomain(topics: TopicProgress[]): { title: string; topics: TopicProgress[] }[] {
  const groups = new Map<string, TopicProgress[]>([...DOMAINS.map((d) => d.title), OTHER].map((title) => [title, []]));
  for (const topic of topics) groups.get(DOMAIN_OF.get(topic.slug) ?? OTHER)!.push(topic);
  return [...groups].filter(([, members]) => members.length > 0).map(([title, members]) => ({ title, topics: members }));
}
