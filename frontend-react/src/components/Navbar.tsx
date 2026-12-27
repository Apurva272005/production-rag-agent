import { useState } from 'react'
import { Menu, X } from 'lucide-react'
import { BrandLogo } from './BrandLogo'

interface NavbarProps {
  onSignIn: () => void
  onOpenApp?: () => void
  isSignedIn?: boolean
}

const NAV_LINKS = [
  { label: 'Why', href: '#problem' },
  { label: 'How it works', href: '#how-it-works' },
  { label: 'Preview', href: '#preview' },
  { label: 'Roles', href: '#roles' },
  { label: 'FAQ', href: '#faq' },
]

export function Navbar({ onSignIn, onOpenApp, isSignedIn = false }: NavbarProps) {
  const [menuOpen, setMenuOpen] = useState(false)

  return (
    <header className="sticky top-0 z-50 border-b border-line bg-cream/90 backdrop-blur-md">
      <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3.5 sm:px-6">
        <a href="#top" className="rounded-lg focus-visible:outline-accent" aria-label="RAG Institute Assistant home">
          <BrandLogo />
        </a>

        <nav className="hidden items-center gap-7 md:flex" aria-label="Primary">
          {NAV_LINKS.map((link) => (
            <a
              key={link.href}
              href={link.href}
              className="text-sm font-medium text-ink-muted transition-colors hover:text-ink"
            >
              {link.label}
            </a>
          ))}
        </nav>

        <div className="flex items-center gap-2.5">
          {isSignedIn && onOpenApp ? (
            <button
              type="button"
              onClick={onOpenApp}
            className="inline-flex cursor-pointer rounded-full bg-ink px-3 py-2 text-xs font-semibold text-cream transition hover:bg-accent sm:px-5 sm:text-sm"
            >
              Open app
            </button>
          ) : (
            <button
              type="button"
              onClick={onSignIn}
            className="inline-flex cursor-pointer rounded-full bg-ink px-3 py-2 text-xs font-semibold text-cream transition hover:bg-accent sm:px-5 sm:text-sm"
            >
              Sign in
            </button>
          )}

          <button
            type="button"
            onClick={() => setMenuOpen((prev) => !prev)}
            className="inline-flex h-10 w-10 cursor-pointer items-center justify-center rounded-full border border-line bg-surface text-ink md:hidden"
            aria-label={menuOpen ? 'Close menu' : 'Open menu'}
            aria-expanded={menuOpen}
            aria-controls="mobile-navigation"
          >
            {menuOpen ? <X size={18} /> : <Menu size={18} />}
          </button>
        </div>
      </div>

      {menuOpen && (
        <div id="mobile-navigation" className="border-t border-line bg-cream px-4 pb-5 pt-3 md:hidden">
          <nav className="flex flex-col gap-3" aria-label="Mobile">
            {NAV_LINKS.map((link) => (
              <a
                key={link.href}
                href={link.href}
                onClick={() => setMenuOpen(false)}
                className="rounded-lg px-2 py-1.5 text-base font-medium text-ink transition hover:bg-cream-dark"
              >
                {link.label}
              </a>
            ))}
            <button
              type="button"
              onClick={() => {
                setMenuOpen(false)
                if (isSignedIn && onOpenApp) onOpenApp()
                else onSignIn()
              }}
              className="mt-2 w-full cursor-pointer rounded-full bg-ink px-5 py-2.5 text-center text-sm font-semibold text-cream transition hover:bg-accent"
            >
              {isSignedIn ? 'Open app' : 'Sign in'}
            </button>
          </nav>
        </div>
      )}
    </header>
  )
}
