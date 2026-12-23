import { AdaptiveSetting } from "@/components/settings/adaptive-setting";
import { LevelSetting } from "@/components/settings/level-setting";
import { YourData } from "@/components/settings/your-data";
import { SiteHeader } from "@/components/site-header";

export default function SettingsPage() {
  return (
    <>
      <SiteHeader />
      <main className="mx-auto max-w-3xl px-5 py-10 sm:px-8">
        <h1 className="font-serif text-3xl font-semibold tracking-tight">Settings</h1>
        <div className="mt-8">
          <LevelSetting />
        </div>
        <div className="mt-10 border-t border-rule pt-8">
          <AdaptiveSetting />
        </div>
        <div className="mt-10 border-t border-rule pt-8">
          <YourData />
        </div>
      </main>
    </>
  );
}
