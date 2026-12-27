import { useState } from 'react'
import { FileText, Loader2, MessageSquareQuote, Sparkles } from 'lucide-react'
import { askQuestion, type AskResult } from '../lib/api'
import { AnswerContent } from './AnswerContent'
import { Reveal } from './Reveal'

const SUGGESTIONS = [
  'What are the key prerequisites in the syllabus?',
  'Summarize the decisions in the latest meeting.',
  'What does the evaluation scheme say?',
]

interface ChatPreviewProps {
  onAskClick: () => void
  getApiToken?: () => Promise<string>
  canAskLive: boolean
}

export function ChatPreview({ onAskClick, getApiToken, canAskLive }: ChatPreviewProps) {
  const [question, setQuestion] = useState('')
  const [result, setResult] = useState<AskResult | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function ask(questionText: string) {
    if (!canAskLive || !getApiToken) {
      onAskClick()
      return
    }
    if (loading) return
    setQuestion(questionText)
    setResult(null)
    setError(null)
    setLoading(true)
    try {
      const token = await getApiToken()
      setResult(await askQuestion(token, { question: questionText }))
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not get an answer. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <section id="preview" className="mx-auto max-w-6xl px-4 py-20 sm:px-6 sm:py-28">
      <div className="grid items-start gap-10 lg:grid-cols-12">
        <Reveal className="lg:col-span-5">
          <p className="text-xs font-bold uppercase tracking-[0.12em] text-accent">Live chat preview</p>
          <h2 className="font-display mt-3 text-3xl font-bold leading-tight tracking-[-0.025em] text-ink sm:text-5xl">
            Ask away. Then check the page.
          </h2>
          <p className="mt-4 text-base leading-relaxed text-ink-muted">
            Choose a question to try the assistant with documents available to your role.
          </p>
          <div className="mt-7 flex flex-wrap gap-2.5" aria-label="Suggested questions">
            {SUGGESTIONS.map((suggestion) => (
              <button
                key={suggestion}
                type="button"
                onClick={() => void ask(suggestion)}
                disabled={loading}
                className="cursor-pointer rounded-full border border-line bg-surface px-4 py-2 text-left text-sm font-medium text-ink transition hover:border-ink disabled:cursor-wait disabled:opacity-60"
              >
                {suggestion}
              </button>
            ))}
          </div>
          {!canAskLive && <p className="mt-4 text-xs leading-relaxed text-ink-muted">Sign in with an eligible CHARUSAT account to try a question.</p>}
        </Reveal>

        <Reveal delayMs={100} className="lg:col-span-7">
          <div className="rounded-3xl border border-line bg-surface p-5 shadow-[0_18px_50px_rgba(24,22,20,0.06)] sm:p-7">
            <div className="flex items-center justify-between gap-3 border-b border-line pb-4">
              <div className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.08em] text-ink-muted">
                <Sparkles size={14} className="text-accent" aria-hidden="true" /> Ask the assistant
              </div>
              <span className="rounded-full bg-cream-dark px-3 py-1 text-xs font-medium text-ink-muted">
                {canAskLive ? 'Connected' : 'Sign in to try'}
              </span>
            </div>

            <div className="min-h-[220px] py-5" aria-live="polite" aria-busy={loading}>
              {question && (
                <div className="ml-auto mb-5 max-w-[85%] rounded-2xl rounded-br-sm bg-ink px-4 py-3 text-sm font-medium text-cream">
                  {question}
                </div>
              )}
              {loading ? (
                <p role="status" className="inline-flex items-center gap-2 text-sm text-ink-muted">
                  <Loader2 size={17} className="animate-spin text-accent" aria-hidden="true" /> Searching your available documents…
                </p>
              ) : error ? (
                <p role="alert" className="rounded-2xl border border-accent/40 bg-accent-soft p-4 text-sm text-ink">{error}</p>
              ) : result ? (
                <div className="rounded-2xl rounded-bl-sm border border-line bg-cream p-4 sm:p-5">
                  <AnswerContent content={result.answer} />
                  {result.citations.length > 0 ? (
                    <ul className="mt-4 space-y-2" aria-label="Sources">
                      {result.citations.map((citation) => (
                        <li key={citation.index} className="flex items-start gap-3 rounded-xl border border-line bg-surface p-3">
                          <FileText size={16} className="mt-0.5 shrink-0 text-accent" aria-hidden="true" />
                          <div className="min-w-0">
                            <p className="break-words text-xs font-semibold text-ink">[{citation.index}] {citation.source_id}</p>
                            <p className="mt-0.5 text-xs text-ink-muted">Page {citation.page_number}{citation.ocr_used ? ' · OCR' : ''}</p>
                          </div>
                        </li>
                      ))}
                    </ul>
                  ) : <p className="mt-4 text-xs text-ink-muted">No source citations were returned for this answer.</p>}
                </div>
              ) : (
                <div className="flex min-h-[190px] flex-col items-center justify-center text-center">
                  <div className="inline-flex h-12 w-12 items-center justify-center rounded-2xl bg-accent-soft text-accent">
                    <MessageSquareQuote size={22} aria-hidden="true" />
                  </div>
                  <p className="mt-4 text-sm font-semibold text-ink">A good question is a great start.</p>
                  <p className="mt-1 max-w-xs text-sm text-ink-muted">
                    {canAskLive ? 'Pick a question to see a real answer here.' : 'Sign in, then pick a question to see an answer and its sources.'}
                  </p>
                </div>
              )}
            </div>

            <div className="flex items-center justify-between gap-3 border-t border-line pt-4">
              <p className="text-xs text-ink-muted">Answers use the documents available to your role.</p>
              <button type="button" onClick={onAskClick} className="shrink-0 cursor-pointer rounded-full bg-ink px-4 py-2 text-xs font-semibold text-cream transition hover:bg-accent">
                Open full chat
              </button>
            </div>
          </div>
        </Reveal>
      </div>
    </section>
  )
}
