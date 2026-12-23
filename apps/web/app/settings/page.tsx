import { AdaptiveSetting } from "@/components/settings/adaptive-setting";
import { SiteHeader } from "@/components/site-header";

export default function SettingsPage() {
  return (
    <>
      <SiteHeader />
      <main className="mx-auto max-w-3xl px-5 py-10 sm:px-8">
        <h1 className="font-serif text-3xl font-semibold tracking-tight">Settings</h1>
        <div className="mt-8">
          <AdaptiveSetting />
        </div>
      </main>
    </>
  );
}
