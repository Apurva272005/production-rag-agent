import { ArrowDownRight, ArrowRight, FileText, Sparkles } from 'lucide-react'
import { Reveal } from './Reveal'

interface HeroProps {
  onAskClick: () => void
}

export function Hero({ onAskClick }: HeroProps) {
  return (
    <section id="top" className="mx-auto max-w-7xl overflow-hidden px-4 pb-16 pt-12 sm:px-6 sm:pb-24 sm:pt-20">
      <div className="grid items-center gap-12 lg:grid-cols-[1.08fr_0.92fr] lg:gap-10">
        <div>
          <Reveal>
            <p className="inline-flex items-center gap-2 rounded-full border border-line bg-surface px-3.5 py-2 text-[11px] font-bold uppercase tracking-[0.1em] text-ink-muted">
              <Sparkles size={14} className="text-accent" aria-hidden="true" />
              Made for the CHARUSAT community
            </p>
          </Reveal>

          <Reveal delayMs={60}>
            <h1 className="font-display mt-7 max-w-4xl text-[clamp(3.35rem,7vw,6.8rem)] font-bold leading-[0.99] tracking-[-0.045em] text-ink">
              Big questions.<br />
              <span className="text-accent">Clear answers.</span>
            </h1>
          </Reveal>

          <Reveal delayMs={120}>
            <p className="mt-7 max-w-xl text-lg leading-relaxed text-ink-muted sm:text-xl">
              Ask your documents. Follow every answer to its source.
            </p>
          </Reveal>

          <Reveal delayMs={180}>
            <div className="mt-9 flex flex-wrap items-center gap-4">
              <button
                type="button"
                onClick={onAskClick}
                className="group inline-flex cursor-pointer items-center gap-3 rounded-full bg-ink px-7 py-4 text-sm font-semibold text-cream transition hover:bg-accent active:scale-[0.98]"
              >
                Ask a question
                <ArrowRight size={18} className="transition-transform group-hover:translate-x-1" aria-hidden="true" />
              </button>
              <a href="#how-it-works" className="inline-flex items-center gap-2 rounded-full px-3 py-3 text-sm font-semibold text-ink underline decoration-accent decoration-2 underline-offset-4">
                See how it works <ArrowDownRight size={16} aria-hidden="true" />
              </a>
            </div>
          </Reveal>
        </div>

        <Reveal delayMs={120}>
          <div className="hero-art" aria-hidden="true">
            <div className="hero-art-label"><Sparkles size={15} /> THE SHORTCUT TO CLARITY</div>
            <div className="hero-paper hero-paper-back" />
            <div className="hero-paper hero-paper-front">
              <div className="hero-paper-heading"><FileText size={20} /><span>INSTITUTE DOCUMENT</span><span>✳</span></div>
              <div className="hero-paper-title">A little less<br />searching.</div>
              <div className="hero-paper-line wide" />
              <div className="hero-paper-line" />
              <div className="hero-paper-line short" />
              <div className="hero-paper-citation"><span>↗</span> SOURCE + PAGE</div>
            </div>
            <div className="hero-art-stamp">ASK<br /><span>FIND</span><br />VERIFY</div>
            <div className="hero-art-footer"><span>GOOD QUESTIONS WELCOME</span><span>✳</span></div>
          </div>
        </Reveal>
      </div>
    </section>
  )
}
