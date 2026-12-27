import { useCallback, useEffect, useRef, useState, type ChangeEvent, type FormEvent } from 'react'
import { AlertCircle, CheckCircle2, FileUp, Loader2, Lock, Trash2 } from 'lucide-react'
import type { UserRole } from '../lib/access'
import { deleteDocument, fetchSources, uploadDocument } from '../lib/api'

interface UploadJob {
  id: string
  filename: string
  visibility: string
  department: string
  status: 'processing' | 'ready' | 'empty' | 'error'
  detail: string
}

interface UploadPageProps {
  role: UserRole
  department: string | null
  getApiToken: () => Promise<string>
}

export function UploadPage({ role, department: userDepartment, getApiToken }: UploadPageProps) {
  const [file, setFile] = useState<File | null>(null)
  const [sourceId, setSourceId] = useState<string>('')
  const [visibility, setVisibility] = useState<string>('student')
  const [department, setDepartment] = useState<string>(userDepartment ?? '')
  const [jobs, setJobs] = useState<UploadJob[]>([])
  const [sources, setSources] = useState<string[]>([])
  const [loadingSources, setLoadingSources] = useState(false)
  const [sourcesError, setSourcesError] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const fileInput = useRef<HTMLInputElement>(null)

  const loadSources = useCallback(async () => {
    setLoadingSources(true)
    setSourcesError(false)
    try {
      const token = await getApiToken()
      setSources(await fetchSources(token))
    } catch {
      setSourcesError(true)
    } finally {
      setLoadingSources(false)
    }
  }, [getApiToken])

  useEffect(() => {
    if (role !== 'student') {
      void loadSources()
    }
  }, [role, loadSources])

  if (role === 'student') {
    return (
      <div className="mx-auto max-w-xl rounded-3xl border border-line bg-surface p-8 text-center">
        <div className="mx-auto inline-flex h-12 w-12 items-center justify-center rounded-2xl bg-accent-soft text-accent">
          <Lock size={22} aria-hidden="true" />
        </div>
        <h1 className="font-display mt-4 text-2xl font-bold text-ink">
          Upload restricted
        </h1>
        <p className="mt-2 text-sm text-ink-muted">
          Only Faculty and Admins can upload or manage institute documents.
        </p>
      </div>
    )
  }

  const visibilityOptions =
    role === 'admin'
      ? ['public', 'student', 'faculty', 'admin']
      : ['public', 'student', 'faculty']

  function handleFileChange(e: ChangeEvent<HTMLInputElement>) {
    setError(null)
    const selected = e.target.files?.[0] ?? null
    if (selected && selected.type !== 'application/pdf' && !selected.name.toLowerCase().endsWith('.pdf')) {
      setError('Please select a PDF file.')
      setFile(null)
      return
    }
    setFile(selected)
    if (selected) {
      setSourceId(selected.name.replace(/\.pdf$/i, ''))
    }
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault()
    if (!file || uploading) {
      setError('Select a PDF document before uploading.')
      return
    }
    setError(null)
    setUploading(true)
    const jobId = `${Date.now()}`
    const activeDept = department.trim()

    setJobs((prev) => [
      {
        id: jobId,
        filename: file.name,
        visibility,
        department: activeDept || 'Default',
        status: 'processing',
        detail: 'Reading the document and making its pages searchable…',
      },
      ...prev,
    ])

    try {
      const token = await getApiToken()
      const res = await uploadDocument(token, {
        file,
        source_id: sourceId,
        visibility,
        department: activeDept,
      })
      setJobs((prev) =>
        prev.map((j) =>
          j.id === jobId
            ? {
                ...j,
                status: res.status === 'success' ? 'ready' : res.status === 'empty' ? 'empty' : 'error',
                detail: res.status === 'success'
                  ? `Indexed ${res.chunks_ingested} passages as "${res.source_id}".`
                  : res.status === 'empty'
                    ? 'No readable content was found in this document.'
                    : `The server returned upload status: ${res.status}.`,
              }
            : j,
        ),
      )
      setFile(null)
      setSourceId('')
      if (fileInput.current) fileInput.current.value = ''
      await loadSources()
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Upload failed.'
      setError(message)
      setJobs((prev) =>
        prev.map((j) =>
          j.id === jobId
            ? { ...j, status: 'error', detail: message }
            : j,
        ),
      )
    } finally {
      setUploading(false)
    }
  }

  async function handleDelete(targetSource: string) {
    setError(null)
    try {
      const token = await getApiToken()
      await deleteDocument(token, targetSource)
      await loadSources()
    } catch (err) {
      setError(err instanceof Error ? err.message : `Could not delete ${targetSource}.`)
    }
  }

  return (
    <div className="mx-auto flex w-full max-w-4xl flex-col gap-6">
      <div>
        <p className="text-xs font-bold uppercase tracking-[0.12em] text-accent">
          Workspace &middot; Documents
        </p>
        <h1 className="font-display mt-1.5 text-2xl font-bold tracking-tight text-ink sm:text-4xl">
          Upload institute PDFs
        </h1>
        <p className="mt-2 text-sm text-ink-muted sm:text-base">
          Add a PDF and choose who can find it. Its pages stay connected to the answers they support.
        </p>
      </div>

      {error && (
        <div
          role="alert"
          className="flex items-start gap-2.5 rounded-2xl border border-accent/40 bg-accent-soft px-4 py-3 text-sm text-ink"
        >
          <AlertCircle size={18} className="mt-0.5 shrink-0 text-accent" aria-hidden="true" />
          <span>{error}</span>
        </div>
      )}

      <form
        onSubmit={handleSubmit}
        className="space-y-5 rounded-3xl border border-line bg-surface p-5 sm:p-7"
      >
        <label className="flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed border-line bg-cream px-6 py-10 text-center transition hover:border-accent focus-within:border-accent focus-within:outline-2 focus-within:outline-offset-2 focus-within:outline-accent">
          <div className="inline-flex h-12 w-12 items-center justify-center rounded-2xl bg-accent-soft text-accent">
            <FileUp size={22} aria-hidden="true" />
          </div>
          <span className="mt-3 text-sm font-semibold text-ink">
            {file ? file.name : 'Choose a PDF file to upload'}
          </span>
          <span className="mt-1 text-xs text-ink-muted">
            PDF documents only &middot; OCR runs automatically on scanned pages
          </span>
          <input
            ref={fileInput}
            type="file"
            accept=".pdf,application/pdf"
            onChange={handleFileChange}
            className="sr-only"
          />
        </label>

        <div className="grid gap-4 sm:grid-cols-3">
          <div>
            <label htmlFor="upload-source-id" className="block text-xs font-semibold uppercase tracking-[0.06em] text-ink-muted">
              Document ID
            </label>
            <input
              id="upload-source-id"
              type="text"
              value={sourceId}
              onChange={(e) => setSourceId(e.target.value)}
              placeholder="e.g. ai_syllabus_2026"
              className="mt-1.5 w-full rounded-xl border border-line bg-cream px-3.5 py-2.5 text-sm text-ink placeholder:text-ink-muted focus:border-ink focus:outline-none"
            />
          </div>

          <div>
            <label htmlFor="upload-visibility" className="block text-xs font-semibold uppercase tracking-[0.06em] text-ink-muted">
              Visibility
            </label>
            <select
              id="upload-visibility"
              value={visibility}
              onChange={(e) => setVisibility(e.target.value)}
              className="mt-1.5 w-full rounded-xl border border-line bg-cream px-3.5 py-2.5 text-sm text-ink focus:border-ink focus:outline-none"
            >
              {visibilityOptions.map((opt) => (
                <option key={opt} value={opt}>
                  {opt.charAt(0).toUpperCase() + opt.slice(1)}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label htmlFor="upload-dept" className="block text-xs font-semibold uppercase tracking-[0.06em] text-ink-muted">
              Department
            </label>
            <input
              id="upload-dept"
              type="text"
              value={department}
              disabled={role === 'faculty'}
              onChange={(e) => setDepartment(e.target.value)}
              placeholder="e.g. cs, ce, it"
              className="mt-1.5 w-full rounded-xl border border-line bg-cream px-3.5 py-2.5 text-sm text-ink placeholder:text-ink-muted focus:border-ink focus:outline-none disabled:opacity-60"
            />
          </div>
        </div>

        {role === 'faculty' && !userDepartment && <p role="alert" className="text-sm text-ink-muted">Your account needs an assigned department before you can upload. Contact an administrator.</p>}
        <button
          type="submit"
          disabled={!file || uploading || (role === 'faculty' && !userDepartment)}
          className="inline-flex cursor-pointer items-center gap-2 rounded-full bg-accent px-6 py-3 text-sm font-semibold text-white transition hover:bg-accent-hover disabled:cursor-not-allowed disabled:opacity-45"
        >
          {uploading ? <Loader2 size={16} className="animate-spin" aria-hidden="true" /> : <FileUp size={16} aria-hidden="true" />}
          {uploading ? 'Processing…' : 'Upload document'}
        </button>
      </form>

      <section aria-live="polite" className="rounded-3xl border border-line bg-surface p-5 sm:p-7">
        <h2 className="text-base font-semibold text-ink">Processing status</h2>
        {jobs.length === 0 ? (
          <p className="mt-3 text-sm text-ink-muted">
            No uploads started in this session yet.
          </p>
        ) : (
          <ul className="mt-4 divide-y divide-line">
            {jobs.map((job) => (
              <li key={job.id} className="flex flex-wrap items-start justify-between gap-3 py-3.5">
                <div className="min-w-0">
                  <p className="truncate text-sm font-semibold text-ink">{job.filename}</p>
                  <p className="mt-0.5 font-mono text-[11px] text-ink-muted">
                    {job.visibility} &middot; {job.department}
                  </p>
                  <p className="mt-1 text-xs text-ink-muted">{job.detail}</p>
                </div>
                <span className="inline-flex items-center gap-1.5 rounded-full bg-cream-dark px-3 py-1 text-xs font-semibold text-ink">
                  {job.status === 'ready' && <CheckCircle2 size={14} className="text-accent" aria-hidden="true" />}
                  {job.status === 'processing' && <Loader2 size={14} className="animate-spin text-accent" aria-hidden="true" />}
                  {(job.status === 'error' || job.status === 'empty') && <AlertCircle size={14} className="text-accent" aria-hidden="true" />}
                  {job.status}
                </span>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section className="rounded-3xl border border-line bg-surface p-5 sm:p-7">
        <div className="flex items-center justify-between gap-2">
          <h2 className="text-base font-semibold text-ink">Indexed documents</h2>
          {loadingSources && <span role="status"><Loader2 size={15} className="animate-spin text-ink-muted" aria-hidden="true" /><span className="sr-only">Loading documents</span></span>}
        </div>
        {sourcesError && <p role="status" className="mt-3 text-sm text-ink-muted">Could not load the document list. Try again by reopening this page.</p>}
        {sources.length === 0 && !sourcesError && !loadingSources ? (
          <p className="mt-3 text-sm text-ink-muted">No documents available for your role yet.</p>
        ) : sources.length > 0 ? (
          <ul className="mt-4 divide-y divide-line">
            {sources.map((src) => (
              <li key={src} className="flex items-center justify-between gap-3 py-3">
                <span className="truncate font-mono text-xs font-medium text-ink sm:text-sm">{src}</span>
                <button
                  type="button"
                  onClick={() => void handleDelete(src)}
                  className="inline-flex shrink-0 cursor-pointer items-center gap-1.5 rounded-full border border-line px-3 py-1.5 text-xs font-semibold text-ink-muted transition hover:border-accent hover:text-accent"
                >
                  <Trash2 size={13} aria-hidden="true" />
                  Delete
                </button>
              </li>
            ))}
          </ul>
        ) : null}
      </section>
    </div>
  )
}
