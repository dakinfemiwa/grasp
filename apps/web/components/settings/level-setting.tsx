"use client";

import { useEffect, useState } from "react";

import { FocusPicker } from "@/components/topics/focus-picker";
import { describeApiError, type LevelFocus, settingsApi } from "@/lib/api";
import { useWithToken } from "@/lib/use-practice-api";

export function LevelSetting() {
  const withToken = useWithToken();
  const [focus, setFocus] = useState<LevelFocus | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    withToken(settingsApi.get)
      .then((s) => !cancelled && setFocus(s.level_focus))
      .catch((e) => !cancelled && setError(describeApiError(e)));
    return () => {
      cancelled = true;
    };
  }, [withToken]);

  async function change(next: LevelFocus) {
    setError(null);
    try {
      setFocus((await withToken(settingsApi.update, { level_focus: next })).level_focus);
    } catch (e) {
      setError(describeApiError(e));
    }
  }

  return (
    <section aria-labelledby="level-heading">
      <h2 id="level-heading" className="font-serif text-xl font-semibold tracking-tight">Your level</h2>
      <p className="mt-2 mb-4 max-w-xl text-sm leading-6">Choose which topics the practice menu shows.</p>
      {error && <p role="alert" className="mb-3 text-sm text-bad">{error}</p>}
      {focus === null ? !error && <p className="text-sm text-muted">Loading…</p> : <FocusPicker value={focus} onChange={change} />}
    </section>
  );
}
