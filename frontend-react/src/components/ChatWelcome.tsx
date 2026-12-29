import { useUser } from '@clerk/clerk-react'
import { Sparkles } from 'lucide-react'

export function ChatWelcome() {
  const { user } = useUser()
  const name = user?.firstName?.trim()
    || user?.username?.trim()
    || user?.fullName?.trim()
    || user?.primaryEmailAddress?.emailAddress.split('@')[0]?.trim()
    || 'there'

  return (
    <div className="m-auto flex w-full max-w-xl flex-col items-center px-2 py-8 text-center">
      <div className="inline-flex h-12 w-12 items-center justify-center rounded-2xl bg-accent-soft text-accent">
        <Sparkles size={22} aria-hidden="true" />
      </div>
      <p className="mt-5 max-w-full break-words text-base font-semibold text-accent">
        Hello, {name}!
      </p>
      <h2 className="font-display mt-2 text-3xl font-bold leading-tight tracking-tight text-ink sm:text-4xl">
        How can I help you today?
      </h2>
    </div>
  )
}
