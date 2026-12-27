import { useCallback, useEffect, useState } from 'react'
import { SignIn, UserButton, useAuth, useClerk, useUser } from '@clerk/clerk-react'
import { FileUp, Home, Loader2, MessageSquare } from 'lucide-react'
import { AccessDenied } from './components/AccessDenied'
import { BrandLogo } from './components/BrandLogo'
import { ChatPreview } from './components/ChatPreview'
import { FaqAccordion } from './components/FaqAccordion'
import { FeatureMarquee } from './components/FeatureMarquee'
import { FooterCta } from './components/FooterCta'
import { Hero } from './components/Hero'
import { HowItWorks } from './components/HowItWorks'
import { Navbar } from './components/Navbar'
import { ProblemSection } from './components/ProblemSection'
import { RolesSection } from './components/RolesSection'
import { resolveCharusatRole } from './lib/access'
import { ApiError, fetchMe, type UserProfile } from './lib/api'
import { ChatPage } from './pages/ChatPage'
import { UploadPage } from './pages/UploadPage'

type View = 'landing' | 'signin' | 'chat' | 'upload'

const JWT_TEMPLATE = import.meta.env.VITE_CLERK_JWT_TEMPLATE ?? 'rag-api'
const SIGN_IN_INTENT = 'rag-open-workspace-after-sign-in'
const CLERK_ENABLED = Boolean(
  import.meta.env.VITE_CLERK_PUBLISHABLE_KEY &&
    !import.meta.env.VITE_CLERK_PUBLISHABLE_KEY.includes('replace_me'),
)

function LandingView({
  isSignedIn,
  onSignIn,
  onOpenApp,
  getApiToken,
  canAskLive = false,
}: {
  isSignedIn: boolean
  onSignIn: () => void
  onOpenApp: () => void
  getApiToken?: () => Promise<string>
  canAskLive?: boolean
}) {
  const handleAsk = isSignedIn ? onOpenApp : onSignIn
  return (
    <div className="min-h-screen bg-cream text-ink">
      <a href="#main-content" className="sr-only z-50 rounded-lg bg-ink px-4 py-2 text-cream focus:not-sr-only focus:fixed focus:left-4 focus:top-4">Skip to content</a>
      <Navbar isSignedIn={isSignedIn} onSignIn={onSignIn} onOpenApp={onOpenApp} />
      <main id="main-content">
        <Hero onAskClick={handleAsk} />
        <FeatureMarquee />
        <ProblemSection />
        <HowItWorks />
        <ChatPreview onAskClick={handleAsk} getApiToken={getApiToken} canAskLive={canAskLive} />
        <RolesSection />
        <FaqAccordion />
      </main>
      <FooterCta onAskClick={handleAsk} />
    </div>
  )
}

function ClerkApp() {
  const { isSignedIn, isLoaded, getToken } = useAuth()
  const { user, isLoaded: userLoaded } = useUser()
  const { signOut } = useClerk()
  const [view, setView] = useState<View>(() => {
    try { return sessionStorage.getItem(SIGN_IN_INTENT) ? 'signin' : 'landing' } catch { return 'landing' }
  })
  const [profile, setProfile] = useState<UserProfile | null>(null)
  const [backendDenied, setBackendDenied] = useState(false)
  const [verifying, setVerifying] = useState(false)
  const [verificationError, setVerificationError] = useState<string | null>(null)
  const [verificationAttempt, setVerificationAttempt] = useState(0)

  const email = user?.primaryEmailAddress?.emailAddress ?? null
  const clientRole = resolveCharusatRole(email)

  function goHome() {
    try { sessionStorage.removeItem(SIGN_IN_INTENT) } catch { /* Storage is optional. */ }
    setView('landing')
  }

  function startSignIn() {
    try { sessionStorage.setItem(SIGN_IN_INTENT, '1') } catch { /* Storage is optional. */ }
    setView('signin')
  }

  const getApiToken = useCallback(async () => {
    const token = await getToken({ template: JWT_TEMPLATE })
    if (!token) throw new Error('Session token unavailable. Please sign in again.')
    return token
  }, [getToken])

  useEffect(() => {
    if (!isSignedIn || !userLoaded || !clientRole) {
      setProfile(null)
      setBackendDenied(false)
      setVerificationError(null)
      setVerifying(false)
      return
    }
    let active = true
    ;(async () => {
      setVerifying(true)
      setProfile(null)
      setBackendDenied(false)
      setVerificationError(null)
      try {
        const token = await getApiToken()
        const me = await fetchMe(token)
        if (active) {
          setProfile(me)
          try { sessionStorage.removeItem(SIGN_IN_INTENT) } catch { /* Storage is optional. */ }
        }
      } catch (err) {
        if (active) {
          if (err instanceof ApiError && err.status === 403) setBackendDenied(true)
          else setVerificationError(err instanceof Error ? err.message : 'Could not verify your membership. Please try again.')
        }
      } finally {
        if (active) setVerifying(false)
      }
    })()
    return () => {
      active = false
    }
  }, [isSignedIn, userLoaded, clientRole, getApiToken, verificationAttempt])

  if (view === 'landing' || !isLoaded) {
    return (
      <LandingView
        isSignedIn={Boolean(isSignedIn)}
        onSignIn={startSignIn}
        onOpenApp={() => setView('chat')}
        getApiToken={getApiToken}
        canAskLive={Boolean(isSignedIn && profile && !backendDenied && !verifying)}
      />
    )
  }

  if (!isSignedIn) {
    return (
      <main className="flex min-h-screen flex-col items-center justify-center bg-cream px-4 py-12">
        <button
          type="button"
          onClick={goHome}
          className="mb-6 cursor-pointer rounded-full border border-line bg-surface px-4 py-2 text-xs font-semibold text-ink transition hover:border-ink"
        >
          &larr; Back to home
        </button>
        <SignIn
          fallbackRedirectUrl={window.location.origin}
          signUpFallbackRedirectUrl={window.location.origin}
        />
        <p className="mt-5 max-w-sm text-center text-xs text-ink-muted">
          Use your verified CHARUSAT email address to continue.
        </p>
      </main>
    )
  }

  if (isSignedIn && userLoaded && (!clientRole || backendDenied)) {
    return (
      <AccessDenied
        email={email}
        onSignOut={() => void signOut(goHome)}
        onBackHome={goHome}
      />
    )
  }

  if (isSignedIn && verificationError) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-cream px-4">
        <div role="alert" className="w-full max-w-md rounded-3xl border border-line bg-surface p-8 text-ink">
          <h1 className="font-display text-2xl">Unable to verify your membership</h1>
          <p className="mt-3 text-sm leading-relaxed text-ink-muted">{verificationError}</p>
          <div className="mt-6 flex flex-wrap gap-3">
            <button type="button" onClick={() => setVerificationAttempt((attempt) => attempt + 1)} className="rounded-full bg-ink px-5 py-2.5 text-sm font-semibold text-cream">Try again</button>
            <button type="button" onClick={() => void signOut(goHome)} className="rounded-full border border-line px-5 py-2.5 text-sm font-semibold">Sign out</button>
            <button type="button" onClick={goHome} className="rounded-full border border-line px-5 py-2.5 text-sm font-semibold">Back to home</button>
          </div>
        </div>
      </main>
    )
  }

  if (isSignedIn && (!userLoaded || verifying || !profile)) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-cream px-4">
        <div className="inline-flex items-center gap-2.5 rounded-full border border-line bg-surface px-5 py-3 text-sm font-medium text-ink">
          <Loader2 size={16} className="animate-spin text-accent" />
          Verifying CHARUSAT membership…
        </div>
      </main>
    )
  }

  const activeRole = profile?.role ?? 'student'
  const canUpload = activeRole === 'faculty' || activeRole === 'admin'

  return (
    <div className="flex min-h-screen flex-col bg-cream text-ink">
      <header className="sticky top-0 z-40 border-b border-line bg-cream/90 backdrop-blur-md">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-3 px-4 py-3 sm:px-6">
          <button
            type="button"
            onClick={goHome}
            aria-label="Return to home"
            className="cursor-pointer rounded-lg"
          >
            <BrandLogo compactOnMobile />
          </button>

          <nav className="flex items-center gap-1.5 sm:gap-2" aria-label="App navigation">
            <button
              type="button"
              onClick={() => setView('chat')}
              className={`inline-flex cursor-pointer items-center gap-1.5 rounded-full px-3.5 py-2 text-xs font-semibold transition sm:text-sm ${
                view === 'chat' || view === 'signin'
                  ? 'bg-ink text-cream'
                  : 'text-ink-muted hover:bg-cream-dark hover:text-ink'
              }`}
            >
              <MessageSquare size={15} aria-hidden="true" />
              Chat
            </button>
            {canUpload && (
              <button
                type="button"
                onClick={() => setView('upload')}
                className={`inline-flex cursor-pointer items-center gap-1.5 rounded-full px-3.5 py-2 text-xs font-semibold transition sm:text-sm ${
                  view === 'upload'
                    ? 'bg-ink text-cream'
                    : 'text-ink-muted hover:bg-cream-dark hover:text-ink'
                }`}
              >
                <FileUp size={15} aria-hidden="true" />
                Upload
              </button>
            )}
            <button
              type="button"
              onClick={goHome}
              className="hidden cursor-pointer items-center gap-1.5 rounded-full px-3 py-2 text-xs font-medium text-ink-muted transition hover:bg-cream-dark hover:text-ink sm:inline-flex"
            >
              <Home size={14} aria-hidden="true" />
              Home
            </button>
          </nav>

          <div className="flex items-center gap-2.5">
            <span className="hidden rounded-full bg-accent-soft px-2.5 py-1 text-[11px] font-bold uppercase tracking-[0.06em] text-accent sm:inline-block">
              {activeRole}
            </span>
            <UserButton afterSignOutUrl={window.location.origin} />
          </div>
        </div>
      </header>

      <main className="mx-auto flex w-full max-w-6xl flex-1 px-4 py-8 sm:px-6 sm:py-10">
        {view === 'upload' && canUpload ? (
          <UploadPage
            role={activeRole}
            department={profile?.department ?? null}
            getApiToken={getApiToken}
          />
        ) : (
          <ChatPage getApiToken={getApiToken} />
        )}
      </main>
    </div>
  )
}

function UnconfiguredClerkApp() {
  const [notice, setNotice] = useState(false)
  return (
    <>
      {notice && (
        <div
          role="alert"
          className="fixed bottom-4 left-4 right-4 z-50 mx-auto max-w-md rounded-2xl border border-accent/40 bg-surface p-4 text-sm text-ink shadow-lg"
        >
          <p className="font-semibold text-ink">Clerk key not configured</p>
          <p className="mt-1 text-xs text-ink-muted">
            Copy <span className="font-mono">.env.example</span> to <span className="font-mono">.env</span> and set{' '}
            <span className="font-mono">VITE_CLERK_PUBLISHABLE_KEY</span> to enable sign-in.
          </p>
          <button
            type="button"
            onClick={() => setNotice(false)}
            className="mt-3 cursor-pointer rounded-full bg-ink px-4 py-1.5 text-xs font-semibold text-cream"
          >
            Dismiss
          </button>
        </div>
      )}
      <LandingView
        isSignedIn={false}
        onSignIn={() => setNotice(true)}
        onOpenApp={() => setNotice(true)}
      />
    </>
  )
}

export default function App() {
  return CLERK_ENABLED ? <ClerkApp /> : <UnconfiguredClerkApp />
}
