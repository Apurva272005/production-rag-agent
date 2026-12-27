export function BrandLogo({ className = '', compactOnMobile = false }: { className?: string; compactOnMobile?: boolean }) {
  return (
    <span className={`inline-flex items-center gap-2.5 ${className}`}>
      <svg
        width="32"
        height="32"
        viewBox="0 0 32 32"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        aria-hidden="true"
        className="shrink-0"
      >
        <rect width="32" height="32" rx="9" fill="#181614" />
        <path
          d="M16 7.5L24.5 12.2L16 16.9L7.5 12.2L16 7.5Z"
          fill="#CC401F"
        />
        <path
          d="M7.5 16.6L16 21.3L24.5 16.6"
          stroke="#FAF7F2"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <path
          d="M7.5 21L16 25.5L24.5 21"
          stroke="#FAF7F2"
          strokeOpacity="0.65"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
      <span className={`${compactOnMobile ? 'hidden sm:inline' : ''} font-semibold tracking-tight text-ink text-sm sm:text-[15px] whitespace-nowrap`}>
        RAG Institute Assistant
      </span>
    </span>
  )
}
