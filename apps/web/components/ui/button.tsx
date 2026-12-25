import { cva, type VariantProps } from "class-variance-authority";
import * as React from "react";

import { cn } from "@/lib/utils";

const buttonVariants = cva(
  "inline-flex items-center justify-center gap-2 whitespace-nowrap rounded-md text-sm font-medium transition-colors disabled:pointer-events-none disabled:opacity-50 pointer-coarse:min-h-11",
  {
    variants: {
      variant: {
        default: "bg-accent text-white hover:bg-accent-strong active:bg-accent-strong",
        secondary: "bg-sunk text-ink hover:bg-rule active:bg-rule",
        outline: "border border-rule-strong bg-transparent text-ink hover:border-accent hover:bg-accent-soft active:border-accent active:bg-accent-soft",
        ghost: "text-accent hover:bg-accent-soft active:bg-accent-soft",
        danger: "border border-bad/50 bg-transparent text-bad hover:bg-bad-soft active:bg-bad-soft",
      },
      size: {
        default: "h-10 px-4",
        sm: "h-9 px-3",
        icon: "size-10",
      },
    },
    defaultVariants: { variant: "default", size: "default" },
  },
);

export interface ButtonProps
  extends
    React.ButtonHTMLAttributes<HTMLButtonElement>,
    VariantProps<typeof buttonVariants> {}

const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant, size, ...props }, ref) => (
    <button
      className={cn(buttonVariants({ variant, size, className }))}
      ref={ref}
      {...props}
    />
  ),
);
Button.displayName = "Button";

export { Button, buttonVariants };
