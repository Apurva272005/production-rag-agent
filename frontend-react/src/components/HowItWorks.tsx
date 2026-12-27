import { ArrowRight, Database, FileUp, MessageSquareQuote, Search } from 'lucide-react'
import { Reveal } from './Reveal'

const STEPS = [
  {
    number: '01',
    icon: FileUp,
    title: 'Upload',
    description:
      'Faculty or admins upload PDFs—including scanned handouts—with visibility and department scope.',
  },
  {
    number: '02',
    icon: Database,
    title: 'Index',
    description:
      'The assistant organizes each document into searchable passages while keeping its page numbers.',
  },
  {
    number: '03',
    icon: Search,
    title: 'Retrieve',
    description:
      'Your question is matched with relevant passages from documents your role can access.',
  },
  {
    number: '04',
    icon: MessageSquareQuote,
    title: 'Answer',
    description:
      'A grounded reply brings the relevant information together with source and page citations.',
  },
]

export function HowItWorks() {
  return (
    <section id="how-it-works" className="border-y border-line bg-cream-dark py-20 sm:py-28">
      <div className="mx-auto max-w-6xl px-4 sm:px-6">
        <Reveal>
          <p className="text-xs font-bold uppercase tracking-[0.12em] text-accent">
            How it works
          </p>
          <h2 className="font-display mt-3 max-w-3xl text-3xl font-bold leading-tight tracking-[-0.025em] text-ink sm:text-5xl">
            Upload &rarr; Index &rarr; Retrieve &rarr; Answer
          </h2>
          <p className="mt-4 max-w-2xl text-base leading-relaxed text-ink-muted sm:text-lg">
            Every step keeps document boundaries, source filenames, and page numbers intact so answers stay checkable.
          </p>
        </Reveal>

        <div className="mt-12 grid gap-5 md:grid-cols-2 lg:grid-cols-4">
          {STEPS.map((step, idx) => {
            const Icon = step.icon
            return (
              <Reveal key={step.number} delayMs={idx * 70}>
                <div className="relative flex h-full flex-col rounded-3xl border border-line bg-surface p-6">
                  <div className="flex items-center justify-between">
                    <span className="font-mono text-xs font-semibold text-accent">
                      {step.number}
                    </span>
                    <div className="inline-flex h-10 w-10 items-center justify-center rounded-2xl bg-cream-dark text-ink">
                      <Icon size={18} aria-hidden="true" />
                    </div>
                  </div>
                  <h3 className="mt-6 text-xl font-semibold tracking-tight text-ink">
                    {step.title}
                  </h3>
                  <p className="mt-2.5 text-sm leading-relaxed text-ink-muted">
                    {step.description}
                  </p>
                  {idx < STEPS.length - 1 && (
                    <ArrowRight
                      size={16}
                      aria-hidden="true"
                      className="mt-auto hidden pt-6 text-ink-muted/50 lg:block"
                    />
                  )}
                </div>
              </Reveal>
            )
          })}
        </div>
      </div>
    </section>
  )
}
