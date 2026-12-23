import { clerkSetup } from "@clerk/testing/playwright";
import fs from "node:fs";
import path from "node:path";

export default async function globalSetup() {
  // Fresh database every run.
  const db = path.resolve(__dirname, "../../api/e2e-test.db");
  if (fs.existsSync(db)) fs.rmSync(db);
  // Fetches a short-lived Clerk testing token (bypasses bot protection in the dev instance).
  await clerkSetup();
}
