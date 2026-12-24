"use client";

import { useEffect, useState } from "react";

import { FocusPicker } from "@/components/topics/focus-picker";
import { SettingsSection } from "@/components/settings/settings-section";
import { ErrorNotice } from "@/components/ui/notice";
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
    <SettingsSection id="level-heading" title="Your level">
      <p className="mb-3">Choose which topics the practice menu shows.</p>
      {error && <ErrorNotice className="mb-3">{error}</ErrorNotice>}
      {focus === null ? !error && <p className="text-muted">Loading…</p> : <FocusPicker value={focus} onChange={change} />}
    </SettingsSection>
  );
}
