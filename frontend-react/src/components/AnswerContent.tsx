import { lazy, Suspense } from 'react'

const MarkdownAnswer = lazy(() => import('./MarkdownAnswer'))

export function AnswerContent({ content }: { content: string }) {
  return (
    <Suspense fallback={<p role="status" className="text-sm text-ink-muted">Formatting answer…</p>}>
      <MarkdownAnswer content={content} />
    </Suspense>
  )
}
