import { Check, GraduationCap, ShieldCheck, Users } from 'lucide-react'
import { Reveal } from './Reveal'

const ROLES = [
  {
    icon: GraduationCap,
    title: 'Student',
    domains: 'charusat.edu.in · edu.charusat.org',
    summary: 'Fast, cited answers from shared institute and student-visible documents.',
    permissions: [
      'Ask questions across public and student documents',
      'Inspect source document and page citations',
      'Preview referenced PDF pages',
      'Cannot upload, delete, or view restricted files',
    ],
  },
  {
    icon: Users,
    title: 'Faculty',
    domains: 'charusat.org · charusat.ac.in',
    summary: 'Manage department documents and ask across teaching and policy material.',
    permissions: [
      'Everything students can access',
      'Upload PDFs scoped to your own department',
      'Set public, student, or faculty visibility',
      'Delete documents within your ownership scope',
    ],
  },
  {
    icon: ShieldCheck,
    title: 'Admin',
    domains: 'Configured admin emails',
    summary: 'Full visibility, ingestion control, role management, and audit oversight.',
    permissions: [
      'Search and retrieve across all visibility levels',
      'Upload or remove any institute document',
      'Assign roles and departments via Clerk',
      'Review query activity and audit logs',
    ],
  },
]

export function RolesSection() {
  return (
    <section id="roles" className="border-y border-line bg-cream-dark py-20 sm:py-28">
      <div className="mx-auto max-w-6xl px-4 sm:px-6">
        <Reveal>
          <p className="text-xs font-bold uppercase tracking-[0.12em] text-accent">
            Access &amp; roles
          </p>
          <h2 className="font-display mt-3 max-w-3xl text-3xl font-bold leading-tight tracking-[-0.025em] text-ink sm:text-5xl">
            Built around CHARUSAT membership.
          </h2>
          <p className="mt-4 max-w-2xl text-base leading-relaxed text-ink-muted sm:text-lg">
            Your role is verified on every request by the backend—not just hidden in the UI.
          </p>
        </Reveal>

        <div className="mt-12 grid gap-5 lg:grid-cols-3">
          {ROLES.map((role, idx) => {
            const Icon = role.icon
            return (
              <Reveal key={role.title} delayMs={idx * 70}>
                <article className="flex h-full flex-col rounded-3xl border border-line bg-surface p-6 sm:p-8">
                  <div className="inline-flex h-11 w-11 items-center justify-center rounded-2xl bg-accent-soft text-accent">
                    <Icon size={20} aria-hidden="true" />
                  </div>
                  <h3 className="mt-5 text-2xl font-bold tracking-tight text-ink">
                    {role.title}
                  </h3>
                  <p className="mt-1 font-mono text-[11px] font-medium text-ink-muted">
                    {role.domains}
                  </p>
                  <p className="mt-4 text-sm leading-relaxed text-ink-muted">
                    {role.summary}
                  </p>
                  <ul className="mt-6 space-y-2.5 border-t border-line pt-5 text-sm text-ink">
                    {role.permissions.map((perm) => (
                      <li key={perm} className="flex items-start gap-2.5">
                        <Check size={16} className="mt-0.5 shrink-0 text-accent" aria-hidden="true" />
                        <span>{perm}</span>
                      </li>
                    ))}
                  </ul>
                </article>
              </Reveal>
            )
          })}
        </div>
      </div>
    </section>
  )
}
