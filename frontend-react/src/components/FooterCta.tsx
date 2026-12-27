import { ArrowRight } from 'lucide-react'
import { BrandLogo } from './BrandLogo'
import { Reveal } from './Reveal'

export function FooterCta({ onAskClick }: { onAskClick: () => void }) {
  return (
    <>
      <section className="mx-auto max-w-6xl px-4 pb-20 sm:px-6 sm:pb-24">
        <Reveal>
          <div className="rounded-[2rem] bg-ink px-6 py-14 text-center text-cream sm:px-12 sm:py-20">
            <p className="text-xs font-bold uppercase tracking-[0.12em] text-accent">
              Ready when you are
            </p>
            <h2 className="font-display mx-auto mt-4 max-w-2xl text-3xl font-bold leading-tight tracking-[-0.025em] sm:text-5xl">
              Stop skimming PDFs. Start asking with citations.
            </h2>
            <p className="mx-auto mt-4 max-w-xl text-sm leading-relaxed text-cream/75 sm:text-base">
              Sign in with your verified CHARUSAT email to ask questions or manage your department documents.
            </p>
            <button
              type="button"
              onClick={onAskClick}
              className="group mt-8 inline-flex cursor-pointer items-center gap-2.5 rounded-full bg-accent px-7 py-3.5 text-base font-semibold text-white transition hover:bg-accent-hover active:scale-[0.98]"
            >
              Ask a question
              <ArrowRight
                size={18}
                className="transition-transform group-hover:translate-x-0.5"
                aria-hidden="true"
              />
            </button>
          </div>
        </Reveal>
      </section>

      <footer className="border-t border-line bg-cream-dark">
        <div className="mx-auto flex max-w-6xl flex-col items-start justify-between gap-4 px-4 py-8 text-sm text-ink-muted sm:flex-row sm:items-center sm:px-6">
          <BrandLogo />
          <p className="text-xs sm:text-sm">
            CHARUSAT document intelligence &middot; Access restricted to verified institute members.
          </p>
        </div>
      </footer>
    </>
  )
}
