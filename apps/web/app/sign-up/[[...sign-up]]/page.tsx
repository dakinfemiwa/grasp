import { SignUp } from "@clerk/nextjs";

import { SignUpAgeStep } from "@/components/agreement/sign-up-age-step";
import { AuthShell } from "@/components/auth-shell";

export default function SignUpPage() {
  return (
    <AuthShell>
      <SignUpAgeStep>
        <SignUp />
      </SignUpAgeStep>
    </AuthShell>
  );
}
