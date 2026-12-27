import { BookOpen, Clock, FileSearch, ShieldAlert } from 'lucide-react'
import { Reveal } from './Reveal'

const PAIN_POINTS = [
  {
    icon: Clock,
    title: 'Ctrl+F misses context',
    description:
      'Exact keyword search breaks when policies, electives, or meeting minutes use slightly different wording across PDFs.',
  },
  {
    icon: BookOpen,
    title: 'Scattered annexures & scans',
    description:
      'Important updates live buried inside multi-page Board of Studies PDFs, syllabus packets, and scanned circulars.',
  },
  {
    icon: ShieldAlert,
    title: 'No trace back to the source',
    description:
      'Generic chat tools sound confident without showing which institute document—or which page—backs the answer.',
  },
  {
    icon: FileSearch,
    title: 'Not every file is for everyone',
    description:
      'Students, faculty, and administrators need one workspace that respects visibility and department boundaries automatically.',
  },
]

export function ProblemSection() {
  return (
    <section id="problem" className="mx-auto max-w-6xl px-4 py-20 sm:px-6 sm:py-28">
      <Reveal>
        <p className="text-xs font-bold uppercase tracking-[0.12em] text-accent">
          The problem
        </p>
        <h2 className="font-display mt-3 max-w-3xl text-3xl font-bold leading-tight tracking-[-0.025em] text-ink sm:text-5xl">
          Finding one clear answer in long institute PDFs takes too long.
        </h2>
        <p className="mt-4 max-w-2xl text-base leading-relaxed text-ink-muted sm:text-lg">
          Whether you are checking an elective rule before registration or confirming a committee decision, digging through attachments slows everyone down.
        </p>
      </Reveal>

      <div className="mt-12 grid gap-5 sm:grid-cols-2">
        {PAIN_POINTS.map((item, idx) => {
          const Icon = item.icon
          return (
            <Reveal key={item.title} delayMs={idx * 60}>
              <article className="h-full rounded-3xl border border-line bg-surface p-6 transition hover:border-ink/25 sm:p-8">
                <div className="inline-flex h-11 w-11 items-center justify-center rounded-2xl bg-accent-soft text-accent">
                  <Icon size={20} aria-hidden="true" />
                </div>
                <h3 className="mt-5 text-xl font-semibold tracking-tight text-ink">
                  {item.title}
                </h3>
                <p className="mt-2.5 text-sm leading-relaxed text-ink-muted sm:text-[15px]">
                  {item.description}
                </p>
              </article>
            </Reveal>
          )
        })}
      </div>
    </section>
  )
}
