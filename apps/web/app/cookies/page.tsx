import { CONTACT, LegalPage } from "@/components/legal-page";

export default function CookiesPage() {
  return (
    <LegalPage
      title="Cookie policy"
      sections={[
        ["What we use", <p key="a">Only what is needed to sign you in and keep the service safe. We don’t use advertising or analytics cookies.</p>],
        [
          "Details",
          <ul key="b">
            <li>Sign-in cookies set by our sign-in provider, Clerk, such as __session and __client_uat.</li>
            <li>While you sign up, your browser holds your date of birth until you agree to our terms or close the tab.</li>
            <li>If someone is under 13, their browser remembers that, so the form stays closed. It holds no date.</li>
          </ul>,
        ],
        ["Your choice", <p key="c">These are necessary, so there is no switch for them. You can clear them in your browser, which signs you out. Questions: {CONTACT}.</p>],
      ]}
    />
  );
}
