import { InfoHero, Legal } from '@/components/info/parts'

export function TermsPage() {
  return (
    <>
      <InfoHero eyebrow="Legal" title="Terms of use" text="The simple rules for using FUTSORA." />
      <Legal updated="3 December 2026">
        <h2>Using the service</h2>
        <p>You can browse without an account. To book you need an account with a confirmed email. Give true information and keep your password private.</p>
        <h2>Bookings</h2>
        <ul>
          <li>A booking is a request to use a court for the chosen slots. It is confirmed when the advance payment is confirmed by the payment gateway.</li>
          <li>Unpaid bookings are held for a short time and then released.</li>
          <li>Each venue has its own terms, cancellation window and refund percentage. They are shown on the venue page and you agree to them before booking.</li>
        </ul>
        <h2>Payments and refunds</h2>
        <p>Payments are handled by SSLCommerz. FUTSORA does not store card numbers. A refund is finished only after the gateway confirms it.</p>
        <h2>Your behaviour</h2>
        <ul>
          <li>Do not try to break the service, guess other people's data or book slots you do not plan to use.</li>
          <li>Follow the venue's rules. A venue may refuse entry if its rules are broken.</li>
        </ul>
        <h2>The assistant</h2>
        <p>The AI assistant can be wrong. It never books or pays for you. Check the booking page for the final slot and price.</p>
        <h2>Changes</h2>
        <p>These terms can change. Using the service after a change means you accept it.</p>
      </Legal>
    </>
  )
}

export function PrivacyPage() {
  return (
    <>
      <InfoHero eyebrow="Legal" title="Privacy" text="What we keep, why, and who sees it." />
      <Legal updated="3 December 2026">
        <h2>What we keep</h2>
        <ul>
          <li>Your name, email, phone and a one-way hash of your password.</li>
          <li>Your bookings and payments (amount, status, gateway reference). Never your card number.</li>
          <li>An optional profile photo, stored with Cloudinary.</li>
          <li>For signed in users, the questions asked to the assistant and which tools it used.</li>
        </ul>
        <h2>Who sees it</h2>
        <ul>
          <li>Venue staff and admins see bookings, names and phone numbers they need to run the venue.</li>
          <li>SSLCommerz handles your payment on its own page.</li>
          <li>Assistant questions are sent to the AI provider to produce an answer. Your name, email and phone are not added to them. Do not type private details in the chat.</li>
          <li>Confirmation emails are sent through the email provider.</li>
        </ul>
        <h2>Your choices</h2>
        <ul>
          <li>You can change your name, phone, photo and password in Profile.</li>
          <li>Guests who use the assistant are not stored.</li>
        </ul>
        <h2>Security</h2>
        <p>Passwords are hashed, sign in links expire, and the server checks every payment with the gateway. No system is perfect, so tell the venue or admin if you notice a problem.</p>
      </Legal>
    </>
  )
}
