import * as React from "react";

import { cn } from "@/lib/utils";

export function PageTitle({ className, ...props }: React.ComponentProps<"h1">) {
  return <h1 className={cn("font-heading text-3xl font-semibold tracking-tight", className)} {...props} />;
}

export function SectionTitle({ className, ...props }: React.ComponentProps<"h2">) {
  return <h2 className={cn("font-heading text-xl font-semibold tracking-tight", className)} {...props} />;
}

/** One step below SectionTitle in size. `as` keeps the heading order right where no h2 sits above it. */
export function SubsectionTitle({ as: Tag = "h3", className, ...props }: React.ComponentProps<"h3"> & { as?: "h2" | "h3" }) {
  return <Tag className={cn("font-heading text-lg font-semibold", className)} {...props} />;
}
