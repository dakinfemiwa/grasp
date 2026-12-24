import { SiteHeader } from "@/components/site-header";
import { PageTitle } from "@/components/ui/heading";
import { cn } from "@/lib/utils";

/** Content widths, without padding: catalogue 960px, reading and working 704px, overview 640px. */
const WIDTH = {
  catalogue: "max-w-5xl",
  workspace: "max-w-3xl",
  overview: "max-w-[44rem]",
} as const;

/** Every signed-in and legal page: one header, three column widths, one title style. */
export function PageShell({
  title,
  intro,
  width = "workspace",
  children,
}: {
  title?: string;
  intro?: string;
  width?: keyof typeof WIDTH;
  children: React.ReactNode;
}) {
  return (
    <>
      <SiteHeader />
      <main id="content" tabIndex={-1} className={cn("mx-auto w-full px-5 py-8 outline-none sm:px-8 sm:py-10", WIDTH[width])}>
        {title && <PageTitle>{title}</PageTitle>}
        {intro && <p className="mt-3 max-w-2xl leading-7 text-muted">{intro}</p>}
        {children}
      </main>
    </>
  );
}
