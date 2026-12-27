import { useEffect, useState, type FormEvent } from 'react'
import { AlertCircle, Download, Eye, FileText, Loader2, Send, Sparkles, X } from 'lucide-react'
import { AnswerContent } from '../components/AnswerContent'
import { ChatControls } from '../components/ChatControls'
import {
  askQuestion,
  exportAnswerPdf,
  fetchPreviewBlob,
  fetchSources,
  type Citation,
} from '../lib/api'

interface ChatMessage {
  id: string
  role: 'user' | 'assistant'
  content: string
  question?: string
  citations?: Citation[]
}

const SUGGESTED_QUESTIONS = [
  'What are the key prerequisites in the syllabus?',
  'Summarize the decisions from the latest BoS meeting.',
  'Which electives are offered this semester?',
  'Explain the evaluation scheme for this course.',
]

interface ChatPageProps {
  getApiToken: () => Promise<string>
}

export function ChatPage({ getApiToken }: ChatPageProps) {
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [sources, setSources] = useState<string[]>([])
  const [sourcesState, setSourcesState] = useState<'loading' | 'ready' | 'error'>('loading')
  const [selectedSource, setSelectedSource] = useState<string>('All documents')
  const [topK, setTopK] = useState<number>(5)
  const [input, setInput] = useState<string>('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [exportingId, setExportingId] = useState<string | null>(null)
  const [previewUrl, setPreviewUrl] = useState<string | null>(null)
  const [previewTitle, setPreviewTitle] = useState<string>('')
  const [previewLoading, setPreviewLoading] = useState(false)

  useEffect(() => {
    let active = true
    setSourcesState('loading')
    ;(async () => {
      try {
        const token = await getApiToken()
        const list = await fetchSources(token)
        if (active) {
          setSources(list)
          setSourcesState('ready')
        }
      } catch {
        if (active) setSourcesState('error')
      }
    })()
    return () => {
      active = false
    }
  }, [getApiToken])

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl)
    }
  }, [previewUrl])

  async function submitQuestion(text: string) {
    const trimmed = text.trim()
    if (!trimmed || loading) return

    setError(null)
    setInput('')
    const userMsg: ChatMessage = {
      id: `${Date.now()}-u`,
      role: 'user',
      content: trimmed,
    }
    setMessages((prev) => [...prev, userMsg])
    setLoading(true)

    try {
      const token = await getApiToken()
      const res = await askQuestion(token, {
        question: trimmed,
        top_k: topK,
        source_id: selectedSource === 'All documents' ? null : selectedSource,
      })
      const assistantMsg: ChatMessage = {
        id: `${Date.now()}-a`,
        role: 'assistant',
        content: res.answer,
        question: trimmed,
        citations: res.citations,
      }
      setMessages((prev) => [...prev, assistantMsg])
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to generate an answer right now.')
    } finally {
      setLoading(false)
    }
  }

  async function handlePreview(sourceId: string, pageNumber: number) {
    setError(null)
    setPreviewUrl(null)
    setPreviewLoading(true)
    setPreviewTitle(`${sourceId} · Page ${pageNumber}`)
    try {
      const token = await getApiToken()
      const blob = await fetchPreviewBlob(token, sourceId, pageNumber)
      const nextUrl = URL.createObjectURL(blob)
      setPreviewUrl((prev) => {
        if (prev) URL.revokeObjectURL(prev)
        return nextUrl
      })
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not load page preview.')
      setPreviewTitle('')
    } finally {
      setPreviewLoading(false)
    }
  }

  async function handleExport(msg: ChatMessage) {
    if (!msg.question || exportingId) return
    setError(null)
    setExportingId(msg.id)
    try {
      const token = await getApiToken()
      const blob = await exportAnswerPdf(token, {
        question: msg.question,
        answer: msg.content,
        citations: msg.citations ?? [],
        source_id: selectedSource,
      })
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `rag_answer_${Date.now()}.pdf`
      a.click()
      URL.revokeObjectURL(url)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not export PDF.')
    } finally {
      setExportingId(null)
    }
  }

  function handleSubmit(e: FormEvent) {
    e.preventDefault()
    void submitQuestion(input)
  }

  return (
    <div className="mx-auto flex w-full max-w-4xl flex-1 flex-col gap-5">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <p className="text-xs font-bold uppercase tracking-[0.12em] text-accent">
            Workspace &middot; Chat
          </p>
          <h1 className="font-display mt-1.5 text-2xl font-bold tracking-tight text-ink sm:text-4xl">
            Ask your documents
          </h1>
        </div>

        <ChatControls
          sources={sources}
          selectedSource={selectedSource}
          onSourceChange={setSelectedSource}
          topK={topK}
          onTopKChange={setTopK}
        />
      </div>

      {sourcesState !== 'ready' || sources.length === 0 ? (
        <p className="text-xs text-ink-muted" role="status">
          {sourcesState === 'loading'
            ? 'Loading your available documents…'
            : sourcesState === 'error'
              ? 'Could not load the document list. You can still try asking a question.'
              : 'No documents are available for your role yet.'}
        </p>
      ) : null}

      {error && (
        <div
          role="alert"
          className="flex items-start gap-2.5 rounded-2xl border border-accent/40 bg-accent-soft px-4 py-3 text-sm text-ink"
        >
          <AlertCircle size={18} className="mt-0.5 shrink-0 text-accent" aria-hidden="true" />
          <span>{error}</span>
        </div>
      )}

      {(previewUrl || previewLoading) && (
        <div className="rounded-3xl border border-line bg-surface p-4 sm:p-5">
          <div className="flex items-center justify-between gap-3 border-b border-line pb-3">
            <p className="truncate font-mono text-xs font-semibold text-ink">{previewTitle}</p>
            <button
              type="button"
              onClick={() => {
                setPreviewUrl((prev) => {
                  if (prev) URL.revokeObjectURL(prev)
                  return null
                })
                setPreviewTitle('')
              }}
              className="inline-flex h-8 w-8 cursor-pointer items-center justify-center rounded-full border border-line text-ink-muted hover:text-ink"
              aria-label="Close preview"
            >
              <X size={15} />
            </button>
          </div>
          {previewLoading ? (
            <div className="flex items-center justify-center gap-2 py-12 text-sm text-ink-muted">
              <Loader2 size={18} className="animate-spin text-accent" />
              Rendering page image…
            </div>
          ) : (
            previewUrl && (
              <img
                src={previewUrl}
                alt={previewTitle}
                loading="lazy"
                className="mt-4 max-h-[520px] w-full rounded-2xl border border-line object-contain"
              />
            )
          )}
        </div>
      )}

      <div className="flex min-h-[380px] flex-1 flex-col rounded-3xl border border-line bg-surface p-4 sm:p-6">
        {messages.length === 0 ? (
          <div className="m-auto flex max-w-xl flex-col items-center py-8 text-center">
            <div className="inline-flex h-12 w-12 items-center justify-center rounded-2xl bg-accent-soft text-accent">
              <Sparkles size={22} aria-hidden="true" />
            </div>
            <h2 className="mt-4 text-lg font-semibold text-ink">
              Start with a question
            </h2>
            <p className="mt-1.5 text-sm text-ink-muted">
              Answers are grounded in documents visible to your role, with source and page citations underneath.
            </p>
            <div className="mt-6 flex flex-wrap justify-center gap-2">
              {SUGGESTED_QUESTIONS.map((q) => (
                <button
                  key={q}
                  type="button"
                  onClick={() => void submitQuestion(q)}
                  className="cursor-pointer rounded-full border border-line bg-cream px-4 py-2 text-xs font-medium text-ink transition hover:border-ink sm:text-sm"
                >
                  {q}
                </button>
              ))}
            </div>
          </div>
        ) : (
          <div role="log" aria-live="polite" aria-relevant="additions text" className="flex flex-1 flex-col gap-5 overflow-y-auto pb-4">
            {messages.map((msg) => (
              <div
                key={msg.id}
                className={msg.role === 'user' ? 'ml-auto max-w-[85%]' : 'max-w-[92%]'}
              >
                {msg.role === 'user' ? (
                  <div className="rounded-2xl rounded-br-sm bg-ink px-4 py-3 text-sm font-medium text-cream sm:text-[15px]">
                    {msg.content}
                  </div>
                ) : (
                  <article className="rounded-2xl rounded-bl-sm border border-line bg-cream px-4 py-5 sm:px-6 sm:py-6">
                    <div className="mb-4 flex items-center gap-2.5 border-b border-line pb-4">
                      <span className="inline-flex h-8 w-8 items-center justify-center rounded-xl bg-accent-soft text-accent">
                        <Sparkles size={16} aria-hidden="true" />
                      </span>
                      <span className="text-xs font-bold uppercase tracking-[0.08em] text-ink-muted">Assistant answer</span>
                    </div>
                    <AnswerContent content={msg.content} />
                  </article>
                )}

                {msg.role === 'assistant' && (
                  <div className="mt-2.5 space-y-2.5">
                    {msg.citations && msg.citations.length > 0 && (
                      <div className="grid gap-2 sm:grid-cols-2">
                        {msg.citations.map((cite) => (
                          <div
                            key={`${msg.id}-c-${cite.index}`}
                            className="flex items-start justify-between gap-2.5 rounded-xl border border-line bg-surface p-3"
                          >
                            <div className="flex min-w-0 items-start gap-2.5">
                              <FileText size={15} className="mt-0.5 shrink-0 text-accent" aria-hidden="true" />
                              <div className="min-w-0">
                                <p className="truncate text-xs font-semibold text-ink">
                                  [{cite.index}] {cite.source_id}
                                </p>
                                <p className="font-mono text-[11px] text-ink-muted">
                                  Page {cite.page_number}
                                  {cite.ocr_used ? ' · OCR' : ''}
                                </p>
                              </div>
                            </div>
                            <button
                              type="button"
                              onClick={() => void handlePreview(cite.source_id, cite.page_number)}
                              className="inline-flex shrink-0 cursor-pointer items-center gap-1 rounded-full border border-line px-2.5 py-1 text-[11px] font-semibold text-ink transition hover:border-ink"
                              title="Preview source page"
                            >
                              <Eye size={12} aria-hidden="true" />
                              Page
                            </button>
                          </div>
                        ))}
                      </div>
                    )}
                    {(!msg.citations || msg.citations.length === 0) && (
                      <p className="text-xs text-ink-muted">No source citations were returned for this answer.</p>
                    )}

                    {msg.question && (
                      <div>
                        <button
                          type="button"
                          onClick={() => void handleExport(msg)}
                          disabled={exportingId === msg.id}
                          className="inline-flex cursor-pointer items-center gap-1.5 rounded-full border border-line bg-surface px-3.5 py-1.5 text-xs font-semibold text-ink transition hover:border-ink disabled:opacity-50"
                        >
                          {exportingId === msg.id ? (
                            <Loader2 size={13} className="animate-spin" aria-hidden="true" />
                          ) : (
                            <Download size={13} aria-hidden="true" />
                          )}
                          Export PDF
                        </button>
                      </div>
                    )}
                  </div>
                )}
              </div>
            ))}

            {loading && (
              <div className="inline-flex items-center gap-2 self-start rounded-2xl border border-line bg-cream px-4 py-3 text-sm text-ink-muted">
                <Loader2 size={16} className="animate-spin text-accent" aria-hidden="true" />
                Searching documents and drafting answer…
              </div>
            )}
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-4 flex items-center gap-2.5 border-t border-line pt-4">
          <label htmlFor="chat-question" className="sr-only">
            Ask a question
          </label>
          <input
            id="chat-question"
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask a question about CHARUSAT documents…"
            className="min-w-0 flex-1 rounded-full border border-line bg-cream px-5 py-3 text-sm text-ink placeholder:text-ink-muted focus:border-ink focus:outline-none sm:text-[15px]"
          />
          <button
            type="submit"
            disabled={!input.trim() || loading}
            className="inline-flex h-11 w-11 shrink-0 cursor-pointer items-center justify-center rounded-full bg-accent text-white transition hover:bg-accent-hover disabled:cursor-not-allowed disabled:opacity-45 sm:w-auto sm:gap-2 sm:px-5"
            aria-label="Send question"
          >
            <Send size={16} aria-hidden="true" />
            <span className="hidden text-sm font-semibold sm:inline">Ask</span>
          </button>
        </form>
      </div>
    </div>
  )
}
