import { useState } from 'react'
import { Pause, Play } from 'lucide-react'

const FEATURES = [
  'Page-level citations',
  'Answers you can verify',
  'Access for your role',
  'Scanned PDF support',
  'Department-scoped uploads',
  'Source page previews',
  'Exportable answers',
]

export function FeatureMarquee() {
  const [paused, setPaused] = useState(false)
  const repeated = [...FEATURES, ...FEATURES]

  return (
    <section
      aria-label="Key features"
      className="relative overflow-hidden border-y border-ink bg-ink py-4"
    >
      <div className="animate-marquee items-center gap-8" style={{ animationPlayState: paused ? 'paused' : undefined }}>
        {repeated.map((feature, idx) => (
          <span
            key={`${feature}-${idx}`}
            aria-hidden={idx >= FEATURES.length ? 'true' : undefined}
            className="inline-flex shrink-0 items-center gap-3 text-sm font-semibold tracking-tight text-cream sm:text-[15px]"
          >
            <span className="h-2 w-2 rounded-full bg-accent" aria-hidden="true" />
            {feature}
          </span>
        ))}
      </div>
      <button
        type="button"
        onClick={() => setPaused((value) => !value)}
        aria-label={paused ? 'Resume scrolling features' : 'Pause scrolling features'}
        className="absolute right-0 top-0 flex h-full items-center bg-ink px-4 text-cream motion-reduce:hidden"
      >
        {paused ? <Play size={15} aria-hidden="true" /> : <Pause size={15} aria-hidden="true" />}
      </button>
    </section>
  )
}
