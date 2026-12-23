"use client";

import { useAuth, useClerk } from "@clerk/nextjs";
import { Loader2 } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";

import { BORN_KEY } from "@/components/agreement/age";
import { DateOfBirth } from "@/components/agreement/date-of-birth";
import { Button } from "@/components/ui/button";
import { agreementApi, type Agreement, describeApiError } from "@/lib/api";
import { useWithToken } from "@/lib/use-practice-api";

// Readable before agreeing, or the person could not see what they are agreeing to.
const OPEN_PATHS = ["/terms", "/privacy", "/cookies", "/sign-in", "/sign-up"];

/** Holds a signed-in user at a pop-up until they have agreed. The API enforces the same rule. */
export function AgreementGate({ children }: { children: React.ReactNode }) {
  const { isLoaded, isSignedIn, userId } = useAuth();
  const pathname = usePathname();
  if (OPEN_PATHS.some((p) => pathname.startsWith(p))) return <>{children}</>;
  if (!isLoaded) return null;
  if (!isSignedIn) return <>{children}</>;
  return <Gate key={userId}>{children}</Gate>;
}

function Gate({ children }: { children: React.ReactNode }) {
  const withToken = useWithToken();
  const { signOut } = useClerk();
  const [agreement, setAgreement] = useState<Agreement | null>(null);
  const [born, setBorn] = useState(() => (typeof window === "undefined" ? "" : (sessionStorage.getItem(BORN_KEY) ?? "")));
  const [terms, setTerms] = useState(false);
  const [privacy, setPrivacy] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    withToken(agreementApi.get)
      .then((a) => !cancelled && setAgreement(a))
      .catch((e) => !cancelled && setError(describeApiError(e)));
    return () => {
      cancelled = true;
    };
  }, [withToken]);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const next = await withToken(agreementApi.agree, {
        date_of_birth: agreement?.age_required ? born : undefined,
        accept_terms: terms,
        privacy_read: privacy,
      });
      sessionStorage.removeItem(BORN_KEY);
      setAgreement(next);
    } catch (err) {
      setError(describeApiError(err));
    } finally {
      setBusy(false);
    }
  }

  if (agreement && !agreement.required) return <>{children}</>;
  if (!agreement)
    return (
      <main className="mx-auto max-w-md px-5 py-16 text-sm">
        {error ? <p role="alert" className="text-bad">{error}</p> : <p className="text-muted">Loading…</p>}
      </main>
    );

  return (
    <div className="fixed inset-0 z-50 grid place-items-center overflow-y-auto bg-ink/40 p-4">
      <form
        role="dialog"
        aria-modal="true"
        aria-labelledby="agreement-heading"
        onSubmit={submit}
        className="w-full max-w-md space-y-4 rounded-lg border border-rule-strong bg-surface p-6 shadow-xl"
      >
        <h2 id="agreement-heading" className="font-serif text-2xl font-semibold tracking-tight">
          Before you use Grasp
        </h2>
        {agreement.age_required && <DateOfBirth value={born} onChange={setBorn} />}
        <label className="flex gap-3 text-sm leading-6">
          <input type="checkbox" className="mt-1 size-4" checked={terms} onChange={(e) => setTerms(e.target.checked)} />
          <span>
            I agree to the{" "}
            <Link href="/terms" target="_blank" className="text-accent underline underline-offset-4">
              Terms and conditions
            </Link>
            .
          </span>
        </label>
        <label className="flex gap-3 text-sm leading-6">
          <input type="checkbox" className="mt-1 size-4" checked={privacy} onChange={(e) => setPrivacy(e.target.checked)} />
          <span>
            I have read the{" "}
            <Link href="/privacy" target="_blank" className="text-accent underline underline-offset-4">
              Privacy policy
            </Link>{" "}
            and{" "}
            <Link href="/cookies" target="_blank" className="text-accent underline underline-offset-4">
              Cookie policy
            </Link>
            .
          </span>
        </label>
        {error && <p role="alert" className="text-sm text-bad">{error}</p>}
        <div className="flex flex-wrap gap-3">
          <Button type="submit" disabled={busy || !terms || !privacy || (agreement.age_required && !born)}>
            {busy && <Loader2 className="size-4 animate-spin" />}
            Agree and continue
          </Button>
          <Button type="button" variant="outline" onClick={() => signOut({ redirectUrl: "/sign-in" })}>
            Sign out
          </Button>
        </div>
      </form>
    </div>
  );
}
