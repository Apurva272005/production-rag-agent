import { useEffect, useRef } from 'react'
import { ChevronDown } from 'lucide-react'

interface ChatControlsProps {
  sources: string[]
  selectedSource: string
  onSourceChange: (source: string) => void
  topK: number
  onTopKChange: (count: number) => void
}

function readableSource(source: string) {
  return source.replace(/_+/g, ' ').replace(/\s+/g, ' ').trim()
}

function compactSource(source: string) {
  const name = readableSource(source)
  return name.length > 34 ? name.slice(0, 31).trimEnd() + '…' : name
}

export function ChatControls({ sources, selectedSource, onSourceChange, topK, onTopKChange }: ChatControlsProps) {
  const documentRef = useRef<HTMLDetailsElement>(null)
  const detailsRef = useRef<HTMLDetailsElement>(null)

  useEffect(() => {
    function closeOnOutsideClick(event: PointerEvent) {
      for (const details of [documentRef.current, detailsRef.current]) {
        if (details?.open && !details.contains(event.target as Node)) {
          details.open = false
        }
      }
    }
    document.addEventListener('pointerdown', closeOnOutsideClick)
    return () => document.removeEventListener('pointerdown', closeOnOutsideClick)
  }, [])

  function closeAndFocus(details: HTMLDetailsElement | null) {
    if (!details) return
    details.open = false
    details.querySelector('summary')?.focus()
  }

  const selectedLabel = selectedSource === 'All documents' ? selectedSource : readableSource(selectedSource)
  const documentOptions = ['All documents', ...sources]

  return (
    <div className="w-full rounded-2xl border border-line bg-surface px-3.5 sm:w-[260px]">
      <div className="flex min-w-0 items-center gap-3 border-b border-line py-2">
        <span className="shrink-0 text-xs font-medium text-ink-muted">Document</span>
        <details
          ref={documentRef}
          className="relative min-w-0 flex-1"
          onKeyDown={(event) => {
            if (event.key === 'Escape' && documentRef.current?.open) {
              closeAndFocus(documentRef.current)
            }
          }}
        >
          <summary
            aria-label={`Choose document. Current: ${selectedLabel}`}
            title={selectedLabel}
            className="flex min-w-0 cursor-pointer list-none items-center justify-end gap-2 rounded-md py-1 text-xs font-semibold text-ink focus-visible:outline-accent [&::-webkit-details-marker]:hidden"
          >
            <span className="min-w-0 truncate">{selectedSource === 'All documents' ? selectedSource : compactSource(selectedSource)}</span>
            <ChevronDown size={14} className="shrink-0 text-ink-muted" aria-hidden="true" />
          </summary>
          <fieldset className="absolute right-[-0.875rem] top-full z-30 mt-3 w-[min(28rem,calc(100vw-2rem))] rounded-2xl border border-line bg-surface p-2 shadow-[0_16px_40px_rgba(24,22,20,0.14)]">
            <legend className="sr-only">Choose a document</legend>
            <p aria-hidden="true" className="px-3 pb-2 pt-1.5 text-[11px] font-bold uppercase tracking-[0.08em] text-ink-muted">Choose a document</p>
            <div className="max-h-[min(22rem,50vh)] space-y-1 overflow-y-auto overscroll-contain">
              {documentOptions.map((source) => {
                const selected = source === selectedSource
                const label = source === 'All documents' ? source : readableSource(source)
                return (
                  <label
                    key={source}
                    title={source}
                    className={`flex cursor-pointer items-start gap-3 rounded-xl px-3 py-3 text-left transition ${selected ? 'bg-accent-soft' : 'hover:bg-cream'}`}
                  >
                    <input
                      type="radio"
                      name="document-scope"
                      value={source}
                      checked={selected}
                      onChange={() => onSourceChange(source)}
                      onClick={() => closeAndFocus(documentRef.current)}
                      className="mt-0.5 h-4 w-4 shrink-0 accent-accent"
                    />
                    <span className="min-w-0 break-words text-sm font-medium leading-5 text-ink">{label}</span>
                  </label>
                )
              })}
            </div>
          </fieldset>
        </details>
      </div>

      <details
        ref={detailsRef}
        className="relative"
        onKeyDown={(event) => {
          if (event.key === 'Escape' && detailsRef.current?.open) {
            closeAndFocus(detailsRef.current)
          }
        }}
      >
        <summary className="flex cursor-pointer list-none items-center justify-between gap-3 py-3 text-xs [&::-webkit-details-marker]:hidden">
          <span className="font-medium text-ink-muted">Passages</span>
          <span className="inline-flex items-center gap-2 font-semibold text-ink">
            {topK} <ChevronDown size={14} className="text-ink-muted" aria-hidden="true" />
          </span>
        </summary>
        <fieldset className="absolute right-0 top-full z-20 mt-1 w-full rounded-xl border border-line bg-surface p-1.5 shadow-[0_12px_32px_rgba(24,22,20,0.12)]">
          <legend className="sr-only">Number of passages</legend>
          {[3, 5, 8, 10].map((count) => (
            <label key={count} className="flex cursor-pointer items-center gap-2.5 rounded-lg px-3 py-2 text-xs text-ink hover:bg-cream">
              <input
                type="radio"
                name="context-passages"
                value={count}
                checked={topK === count}
                onChange={() => onTopKChange(count)}
                onClick={() => closeAndFocus(detailsRef.current)}
                className="accent-accent"
              />
              <span>{count} passages</span>
            </label>
          ))}
        </fieldset>
      </details>
    </div>
  )
}
