"use client";

import {
    SignInButton,
    Show,
    UserButton,
} from "@clerk/nextjs";
import Link from "next/link";

import { buttonVariants } from "@/components/ui/button";
import { cn } from "@/lib/utils";

export function AuthControls() {
  return (
    <div className="flex items-center gap-2">
      <Show when="signed-out">
        <SignInButton mode="modal">
          <button className={cn(buttonVariants({ variant: "ghost", size: "sm" }))}>
            Sign in
          </button>
        </SignInButton>
        <Link href="/sign-up" className={cn(buttonVariants({ size: "sm" }))}>
          Create account
        </Link>
      </Show>
      <Show when="signed-in">
        <UserButton />
      </Show>
    </div>
  );
}
