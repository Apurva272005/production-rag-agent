import { ShieldX } from 'lucide-react'
import { ACCESS_DENIED_MESSAGE } from '../lib/access'

interface AccessDeniedProps {
  email: string | null | undefined
  onSignOut: () => void
  onBackHome: () => void
}

export function AccessDenied({ email, onSignOut, onBackHome }: AccessDeniedProps) {
  return (
    <main className="flex min-h-screen items-center justify-center bg-cream px-4 py-12">
      <div className="w-full max-w-md rounded-3xl border border-line bg-surface p-8 text-center shadow-[0_18px_50px_rgba(24,22,20,0.06)]">
        <div className="mx-auto inline-flex h-14 w-14 items-center justify-center rounded-2xl bg-accent-soft text-accent">
          <ShieldX size={26} aria-hidden="true" />
        </div>
        <h1 className="font-display mt-5 text-2xl font-bold tracking-tight text-ink sm:text-3xl">
          {ACCESS_DENIED_MESSAGE}
        </h1>
        <p className="mt-3 text-sm leading-relaxed text-ink-muted">
          {email ? (
            <>
              <span className="font-mono text-ink">{email}</span> is not an allowed CHARUSAT address.
            </>
          ) : (
            'Your account could not be verified as a CHARUSAT member.'
          )}{' '}
          Please sign in using <span className="font-mono text-xs">charusat.edu.in</span>,{' '}
          <span className="font-mono text-xs">edu.charusat.org</span>,{' '}
          <span className="font-mono text-xs">charusat.org</span>, or{' '}
          <span className="font-mono text-xs">charusat.ac.in</span>.
        </p>
        <div className="mt-7 flex flex-col gap-2.5 sm:flex-row sm:justify-center">
          <button
            type="button"
            onClick={onSignOut}
            className="cursor-pointer rounded-full bg-ink px-6 py-2.5 text-sm font-semibold text-cream transition hover:bg-accent"
          >
            Sign out
          </button>
          <button
            type="button"
            onClick={onBackHome}
            className="cursor-pointer rounded-full border border-line bg-surface px-6 py-2.5 text-sm font-semibold text-ink transition hover:border-ink"
          >
            Back to home
          </button>
        </div>
      </div>
    </main>
  )
}
