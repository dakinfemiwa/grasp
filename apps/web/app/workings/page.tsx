import { redirect } from "next/navigation";

// Working line by line now lives under its topic. Old links, including ?attempt=, still work.
export default async function WorkingsPage({ searchParams }: { searchParams: Promise<{ attempt?: string }> }) {
  const { attempt } = await searchParams;
  redirect(`/practice/linear-equations${attempt ? `?attempt=${Number(attempt)}` : ""}`);
}
