import { CONTACT, LegalPage } from "@/components/legal-page";

// A material change here means bumping AGREEMENT_VERSION in apps/api/app/core/agreement.py.
export default function TermsPage() {
  return (
    <LegalPage
      title="Terms and conditions"
      sections={[
        ["The service", <p key="a">Grasp is a maths practice tool for GCSE and A-level students, run by David Akinfemiwa. Using it means you agree to these terms.</p>],
        ["Who can use it", <p key="b">You must be at least 13. If you are under 18, check with a parent or carer first.</p>],
        ["Your account", <p key="c">Keep your password to yourself and don’t share your account. Don’t put your real name or other personal details in your username or your working.</p>],
        [
          "Fair use",
          <ul key="d">
            <li>Don’t try to break, overload or get around the security of the service.</li>
            <li>Don’t access anyone else’s account or work.</li>
            <li>Don’t copy the questions or content to sell or republish them.</li>
          </ul>,
        ],
        [
          "What to expect",
          <p key="e">
            Marks, feedback, hints and estimates are there to help you practise. They can be wrong, they are not exam grades, and
            Grasp is not connected to or endorsed by any exam board. We may change or stop the service.
          </p>,
        ],
        [
          "Our responsibility",
          <p key="f">
            Nothing here limits your legal rights or our liability where the law does not allow it, including for death or personal
            injury caused by negligence.
          </p>,
        ],
        ["Ending your account", <p key="g">You can delete your account at any time in Settings. We may suspend an account that breaks these terms.</p>],
        ["Law and contact", <p key="h">The law of England and Wales applies, without removing protections you have where you live. Contact: {CONTACT}.</p>],
      ]}
    />
  );
}
