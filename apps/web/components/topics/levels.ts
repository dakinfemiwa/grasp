import type { LevelFocus, TopicLevel } from "@/lib/api";

export const LEVEL_LABEL: Record<TopicLevel, string> = {
  gcse: "GCSE",
  gcse_higher: "GCSE Higher",
  a_level: "A Level",
};

export const FOCUS_OPTIONS: { value: LevelFocus; label: string }[] = [
  { value: "all", label: "All" },
  { value: "gcse", label: "GCSE" },
  { value: "a_level", label: "A Level" },
];

/** GCSE focus includes Higher-tier topics. */
export function inFocus(levels: TopicLevel[], focus: LevelFocus): boolean {
  return focus === "all" || levels.some((l) => (focus === "gcse" ? l !== "a_level" : l === "a_level"));
}
