import { CONTACT, LegalPage } from "@/components/legal-page";

// A material change here means bumping AGREEMENT_VERSION in apps/api/app/core/agreement.py.
export default function PrivacyPage() {
  return (
    <LegalPage
      title="Privacy policy"
      sections={[
        ["Who we are", <p key="a">Grasp is run by David Akinfemiwa, who decides how your data is used. Contact: {CONTACT}.</p>],
        [
          "What we collect",
          <ul key="b">
            <li>Your username and sign-in details. Your password is handled by our sign-in provider; we never see it.</li>
            <li>Your answers, your lines of working, your marks and when you did them.</li>
            <li>Your settings, what you agreed to and when, and that your age was checked. We don’t keep your date of birth.</li>
            <li>If you turn on adaptive practice: estimates of which skills you find easy or hard.</li>
            <li>Technical records such as your IP address, which our servers use to run and protect the service.</li>
          </ul>,
        ],
        [
          "Why we use it",
          <ul key="c">
            <li>To give you questions, avoid repeating ones you have just done, mark them and show your history. We need this to provide the service you asked for.</li>
            <li>To keep the service secure and to fix and improve it. This is our legitimate interest.</li>
            <li>To estimate your skills, only if you turn that on. You can turn it off at any time, which deletes the estimates.</li>
          </ul>,
        ],
        [
          "What we don’t do",
          <p key="d">
            We don’t sell your data or show adverts. We don’t currently use your work for research or to train AI models. If
            that changes we will tell you first.
          </p>,
        ],
        [
          "Who processes it, and where",
          <>
            <p>
              We aim to keep data on servers in the UK or Europe, as most of our users are in the UK. Our database is with Neon
              in London.
            </p>
            <p>
              Some data is processed outside the UK. Our sign-in provider, Clerk, stores account and sign-in data in the United
              States, under its data processing terms.
            </p>
          </>,
        ],
        [
          "How long we keep it",
          <p key="f">
            If you don’t use your account for 12 months, we delete the account and everything in it automatically. Copies in
            backups disappear when the backups expire.
          </p>,
        ],
        [
          "Your rights",
          <>
            <p>
              In Settings you can download a copy of your data or delete your account, which takes effect straight away. You can
              also ask us to correct your data, or object to or limit how we use it. Email {CONTACT}. We normally reply within
              one month.
            </p>
            <p>
              You can complain to the Information Commissioner’s Office at{" "}
              <a className="text-link" href="https://ico.org.uk/make-a-complaint/">
                ico.org.uk
              </a>
              .
            </p>
          </>,
        ],
        [
          "If you are under 18",
          <p key="h">
            You must be at least 13. If anything here is unclear, ask a parent, carer or teacher, or contact us.
          </p>,
        ],
      ]}
    />
  );
}
