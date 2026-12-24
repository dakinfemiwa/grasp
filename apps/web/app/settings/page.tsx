import type { Metadata } from "next";

import { PageShell } from "@/components/page-shell";
import { AdaptiveSetting } from "@/components/settings/adaptive-setting";
import { LevelSetting } from "@/components/settings/level-setting";
import { YourData } from "@/components/settings/your-data";

export const metadata: Metadata = { title: "Settings" };

export default function SettingsPage() {
  return (
    <PageShell title="Settings">
      <div className="mt-4 divide-y divide-rule">
        <LevelSetting />
        <AdaptiveSetting />
        <YourData />
      </div>
    </PageShell>
  );
}
