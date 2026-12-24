"use client";

import { useAuth, useClerk } from "@clerk/nextjs";
import { Loader2 } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";

import { BORN_KEY } from "@/components/agreement/age";
import { DateOfBirth } from "@/components/agreement/date-of-birth";
import { Button } from "@/components/ui/button";
import { Loading } from "@/components/ui/loading";
import { ErrorNotice } from "@/components/ui/notice";
import { agreementApi, type Agreement, describeApiError } from "@/lib/api";
import { useWithToken } from "@/lib/use-practice-api";

// Readable before agreeing, or the person could not see what they are agreeing to.
const OPEN_PATHS = ["/terms", "/privacy", "/cookies", "/sign-in", "/sign-up"];

/** Holds a signed-in user at a pop-up until they have agreed. The API enforces the same rule. */
export function AgreementGate({ children }: { children: React.ReactNode }) {
  const { isLoaded, isSignedIn, userId } = useAuth();
  const pathname = usePathname();
  if (OPEN_PATHS.some((p) => pathname.startsWith(p))) return <>{children}</>;
  if (!isLoaded) return <Opening />;
  if (!isSignedIn) return <>{children}</>;
  return <Gate key={userId}>{children}</Gate>;
}

function Opening() {
  return (
    <main className="mx-auto w-full max-w-3xl px-5 py-10 sm:px-8">
      <Loading label="Opening Grasp…" />
    </main>
  );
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
    return error ? (
      <main className="mx-auto w-full max-w-md px-4 py-16">
        <ErrorNotice>{error}</ErrorNotice>
        <Button className="mt-4" variant="outline" onClick={() => window.location.reload()}>
          Try again
        </Button>
      </main>
    ) : (
      <Opening />
    );

  return (
    <div className="fixed inset-0 z-50 grid place-items-center overflow-y-auto bg-ink/40 p-4">
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="agreement-heading"
        className="w-full max-w-md rounded-lg border border-rule bg-surface p-5 sm:p-7"
      >
        <form onSubmit={submit} className="space-y-4">
          <h2 id="agreement-heading" className="font-heading text-2xl font-semibold tracking-tight">
            Before you use Grasp
          </h2>
          {agreement.age_required && <DateOfBirth value={born} onChange={setBorn} />}
          <label className="flex cursor-pointer gap-3 text-sm leading-6 pointer-coarse:py-2.5">
            <input type="checkbox" className="mt-0.5 size-5 shrink-0 accent-accent" checked={terms} onChange={(e) => setTerms(e.target.checked)} />
            <span>
              I agree to the{" "}
              <Link href="/terms" target="_blank" className="text-link">
                Terms and conditions
              </Link>
              .
            </span>
          </label>
          <label className="flex cursor-pointer gap-3 text-sm leading-6 pointer-coarse:py-2.5">
            <input type="checkbox" className="mt-0.5 size-5 shrink-0 accent-accent" checked={privacy} onChange={(e) => setPrivacy(e.target.checked)} />
            <span>
              I have read the{" "}
              <Link href="/privacy" target="_blank" className="text-link">
                Privacy policy
              </Link>{" "}
              and{" "}
              <Link href="/cookies" target="_blank" className="text-link">
                Cookie policy
              </Link>
              .
            </span>
          </label>
          {error && <ErrorNotice>{error}</ErrorNotice>}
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
    </div>
  );
}
