import { Link } from 'react-router'
import { MessageCircle, Phone, Store } from 'lucide-react'
import { Block, IconCard, InfoHero } from '@/components/info/parts'

export function ContactPage() {
  return (
    <>
      <InfoHero eyebrow="Contact" title="How to get help" text="The fastest answer depends on what you need." />
      <Block>
        <div className="grid gap-4 md:grid-cols-3">
          <IconCard icon={MessageCircle} title="Ask the assistant" text="Open the chat button at the bottom right. It answers in Bangla or English, any time, about courts, prices and rules." />
          <IconCard icon={Store} title="Problem with a booking" text="Contact the venue directly. Its phone number and address are on the venue page. Keep your booking number ready." />
          <IconCard icon={Phone} title="About this project" text="FUTSORA is a university project and has no real support team. There is no contact form, so nothing you type here is sent anywhere." />
        </div>
        <p className="mt-8 text-sm text-muted-foreground">
          Looking for answers first? Read the <Link to="/faq" className="font-medium text-primary hover:underline">FAQ</Link> or{' '}
          <Link to="/how-it-works" className="font-medium text-primary hover:underline">how it works</Link>.
        </p>
      </Block>
    </>
  )
}
