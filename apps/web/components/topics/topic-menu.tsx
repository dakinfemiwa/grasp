"use client";

import { TopicList } from "@/components/topics/topic-list";
import { useOverview } from "@/components/topics/use-overview";

export function TopicMenu() {
  const { overview, error } = useOverview();
  if (error) return <p role="alert" className="text-sm text-bad">{error}</p>;
  if (!overview) return <p className="text-sm text-muted">Loading…</p>;
  return <TopicList topics={overview.topics} />;
}
