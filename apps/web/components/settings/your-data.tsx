"use client";

import { useClerk, useUser } from "@clerk/nextjs";
import { Download, Loader2 } from "lucide-react";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { accountApi, describeApiError } from "@/lib/api";
import { useWithToken } from "@/lib/use-practice-api";

export function YourData() {
  const withToken = useWithToken();
  const { user } = useUser();
  const { signOut } = useClerk();
  const [confirm, setConfirm] = useState("");
  const [busy, setBusy] = useState<"export" | "delete" | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function download() {
    setBusy("export");
    setError(null);
    try {
      const data = await withToken(accountApi.export);
      const file = new Blob([JSON.stringify({ username: user?.username ?? null, ...data }, null, 2)], {
        type: "application/json",
      });
      const link = document.createElement("a");
      link.href = URL.createObjectURL(file);
      link.download = "grasp-my-data.json";
      link.click();
      URL.revokeObjectURL(link.href);
    } catch (e) {
      setError(describeApiError(e));
    } finally {
      setBusy(null);
    }
  }

  async function remove(e: React.FormEvent) {
    e.preventDefault();
    setBusy("delete");
    setError(null);
    try {
      await withToken(accountApi.remove);
    } catch (err) {
      setError(describeApiError(err));
      setBusy(null);
      return;
    }
    // The sign-in account no longer exists, so signing out may fail; leave the page either way.
    await signOut().catch(() => {});
    // A full load on purpose: it drops every trace of the deleted account held in memory.
    // eslint-disable-next-line @next/next/no-location-assign-relative-destination
    window.location.assign("/sign-in");
  }

  return (
    <section aria-labelledby="data-heading">
      <h2 id="data-heading" className="font-serif text-xl font-semibold tracking-tight">
        Your data
      </h2>
      <p className="mt-2 max-w-xl text-sm leading-6">Download a copy of everything Grasp holds about you.</p>
      <Button className="mt-3" variant="outline" onClick={download} disabled={busy !== null}>
        {busy === "export" ? <Loader2 className="size-4 animate-spin" /> : <Download className="size-4" />}
        Download my data
      </Button>

      <form onSubmit={remove} className="mt-8 max-w-xl space-y-3">
        <h3 className="text-sm font-medium">Delete my account</h3>
        <p className="text-sm leading-6">
          This permanently removes your sign-in, your answers, your marks and your settings. It can’t be undone.
        </p>
        <label htmlFor="confirm-delete" className="block text-sm">
          Type <strong>delete</strong> to confirm
        </label>
        <input
          id="confirm-delete"
          value={confirm}
          onChange={(e) => setConfirm(e.target.value)}
          autoComplete="off"
          className="h-10 w-48 rounded-md border border-rule-strong bg-surface px-3 text-sm text-ink"
        />
        <div>
          <Button type="submit" variant="outline" disabled={confirm !== "delete" || busy !== null}>
            {busy === "delete" && <Loader2 className="size-4 animate-spin" />}
            Delete my account
          </Button>
        </div>
      </form>
      {error && <p role="alert" className="mt-3 text-sm text-bad">{error}</p>}
    </section>
  );
}
