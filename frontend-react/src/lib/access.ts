/**
 * Client-side CHARUSAT membership gate (UX mirror of clerk_policy.py).
 * The FastAPI backend ALWAYS remains the authoritative enforcement boundary.
 */

export type UserRole = 'student' | 'faculty' | 'admin'

const STUDENT_DOMAINS = new Set(['charusat.edu.in', 'edu.charusat.org'])
const FACULTY_DOMAINS = new Set(['charusat.org', 'charusat.ac.in'])

function getAdminExceptionEmail(): string {
  return (import.meta.env.VITE_ADMIN_EXCEPTION_EMAIL ?? '').trim().toLowerCase()
}

export function resolveCharusatRole(email: string | null | undefined): UserRole | null {
  const normalized = (email ?? '').trim().toLowerCase()
  const parts = normalized.split('@')
  if (parts.length !== 2 || !parts[0] || !parts[1]) return null

  const [, domain] = parts
  const exception = getAdminExceptionEmail()

  if (exception && normalized === exception) return 'admin'
  if (STUDENT_DOMAINS.has(domain)) return 'student'
  if (FACULTY_DOMAINS.has(domain)) return 'faculty'
  return null
}

export function isCharusatMember(email: string | null | undefined): boolean {
  return resolveCharusatRole(email) !== null
}

export const ACCESS_DENIED_MESSAGE = 'You are not a CHARUSAT Member'
