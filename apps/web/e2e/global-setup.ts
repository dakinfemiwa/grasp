import { clerkSetup } from "@clerk/testing/playwright";
export default async function globalSetup() {
  // (The throwaway database is reset by the API server's start command, which runs before this.)
  // Fetches a short-lived Clerk testing token (bypasses bot protection in the dev instance).
  await clerkSetup();
}
