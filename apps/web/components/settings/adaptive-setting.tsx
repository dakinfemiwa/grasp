"use client";

import { Loader2 } from "lucide-react";
import { useEffect, useState } from "react";

import { SettingsSection } from "@/components/settings/settings-section";
import { Button } from "@/components/ui/button";
import { ErrorNotice } from "@/components/ui/notice";
import { describeApiError, settingsApi } from "@/lib/api";
import { useWithToken } from "@/lib/use-practice-api";

// If this wording changes in substance, bump NOTICE_VERSION in apps/api/app/diagnosis/consent.py.
export function AdaptiveSetting() {
  const withToken = useWithToken();
  const [enabled, setEnabled] = useState<boolean | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    withToken(settingsApi.get)
      .then((s) => !cancelled && setEnabled(s.adaptive_enabled))
      .catch((e) => !cancelled && setError(describeApiError(e)));
    return () => {
      cancelled = true;
    };
  }, [withToken]);

  async function change(next: boolean) {
    setBusy(true);
    setError(null);
    try {
      setEnabled((await withToken(settingsApi.update, { adaptive_enabled: next })).adaptive_enabled);
    } catch (e) {
      setError(describeApiError(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <SettingsSection id="adaptive-heading" title="Adaptive practice">
      <div className="space-y-3">
        <p>
          If you turn this on, Grasp uses the answers you give and the lines you write from then on to
          estimate which skills you are finding easy or hard. It uses that to show confidence labels,
          choose how hard your next question is, suggest what to practise and offer hints.
        </p>
        <p>
          The estimates can be wrong and are not grades. Turning this off deletes them. Your answers
          and marks are kept either way, and you can practise with it off.
        </p>
      </div>
      {error && <ErrorNotice className="mt-4">{error}</ErrorNotice>}
      {enabled === null ? (
        !error && <p className="text-muted">Loading…</p>
      ) : (
        <div className="mt-4 flex flex-wrap items-center gap-4">
          <p role="status" className="font-medium">
            Adaptive practice is {enabled ? "on" : "off"}.
          </p>
          <Button variant="outline" onClick={() => change(!enabled)} disabled={busy}>
            {busy && <Loader2 className="size-4 animate-spin" />}
            {enabled ? "Turn off and delete estimates" : "Turn on"}
          </Button>
        </div>
      )}
    </SettingsSection>
  );
}
