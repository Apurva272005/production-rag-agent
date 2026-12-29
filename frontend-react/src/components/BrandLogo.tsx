import brandLogo from '../assets/rag-institute-logo.png'

export function BrandLogo({ className = '', compactOnMobile = false }: { className?: string; compactOnMobile?: boolean }) {
  return (
    <span className={`inline-flex items-center gap-2.5 ${className}`}>
      <img
        src={brandLogo}
        alt=""
        width="36"
        height="36"
        className="h-9 w-9 shrink-0 rounded-[10px] object-cover object-[55%_center]"
      />
      <span className={`${compactOnMobile ? 'hidden sm:inline' : ''} font-semibold tracking-tight text-ink text-sm sm:text-[15px] whitespace-nowrap`}>
        RAG Institute Assistant
      </span>
    </span>
  )
}
