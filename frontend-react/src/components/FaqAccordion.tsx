import { useState } from 'react'
import { ChevronDown } from 'lucide-react'
import { Reveal } from './Reveal'

const FAQS = [
  {
    question: 'Who can sign in to RAG Institute Assistant?',
    answer:
      'Only verified email addresses under charusat.edu.in, edu.charusat.org, charusat.org, and charusat.ac.in (plus the configured admin exception email). Accounts outside those domains see "You are not a CHARUSAT Member".',
  },
  {
    question: 'How do I know an answer came from an actual document?',
    answer:
      'When source passages are available, the answer displays the document name and page number, with an OCR label for scanned text, so you can check the source.',
  },
  {
    question: 'Can students upload or delete PDFs?',
    answer:
      'No. Document upload and deletion are restricted to Faculty (within their department scope) and Admins. Both the frontend and the FastAPI backend enforce this rule.',
  },
  {
    question: 'What happens with scanned PDFs?',
    answer:
      'When a PDF page has very little embedded text, the ingestion pipeline runs OCR via Tesseract so scanned handouts and circulars remain searchable and clearly marked as OCR-extracted.',
  },
  {
    question: 'How is role-based privacy handled during search?',
    answer:
      'Visibility and department metadata filters are applied directly inside Qdrant before retrieved chunks are passed to the language model, so restricted chunks never enter another role’s prompt.',
  },
]

export function FaqAccordion() {
  const [openIndex, setOpenIndex] = useState<number | null>(0)

  return (
    <section id="faq" className="mx-auto max-w-4xl px-4 py-20 sm:px-6 sm:py-28">
      <Reveal>
        <p className="text-xs font-bold uppercase tracking-[0.12em] text-accent">
          FAQ
        </p>
        <h2 className="font-display mt-3 text-3xl font-bold leading-tight tracking-[-0.025em] text-ink sm:text-5xl">
          Common questions
        </h2>
      </Reveal>

      <div className="mt-10 divide-y divide-line rounded-3xl border border-line bg-surface">
        {FAQS.map((item, idx) => {
          const isOpen = openIndex === idx
          const panelId = `faq-panel-${idx}`
          const btnId = `faq-button-${idx}`
          return (
            <div key={item.question}>
              <button
                id={btnId}
                type="button"
                aria-expanded={isOpen}
                aria-controls={panelId}
                onClick={() => setOpenIndex(isOpen ? null : idx)}
                className="flex w-full cursor-pointer items-center justify-between gap-4 px-5 py-5 text-left text-base font-semibold text-ink transition hover:text-accent sm:px-7 sm:py-6"
              >
                <span>{item.question}</span>
                <ChevronDown
                  size={18}
                  aria-hidden="true"
                  className={`shrink-0 text-ink-muted transition-transform duration-200 ${
                    isOpen ? 'rotate-180 text-accent' : ''
                  }`}
                />
              </button>
              <div
                id={panelId}
                role="region"
                aria-labelledby={btnId}
                hidden={!isOpen}
                className="px-5 pb-6 text-sm leading-relaxed text-ink-muted sm:px-7 sm:text-[15px]"
              >
                {item.answer}
              </div>
            </div>
          )
        })}
      </div>
    </section>
  )
}
