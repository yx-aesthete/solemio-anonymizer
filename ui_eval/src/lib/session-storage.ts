export interface SolutionVersion {
  id: string
  name: string
  version: string
  description: string
  createdAt: Date
}

export interface EvaluationMetrics {
  precision?: number
  recall?: number
  f1Score?: number
  accuracy?: number
  // Manual evaluation
  correctDetections?: number
  missedDetections?: number
  falsePositives?: number
  notes?: string
}

export interface AnonymizationSession {
  id: string
  name: string
  inputText: string
  outputText: string
  detectedTokens: string[]
  createdAt: Date
  updatedAt: Date
  solutionVersion?: SolutionVersion
  expectedOutput?: string // Ground truth for evaluation
  evaluation?: EvaluationMetrics
  tags?: string[]
  isEvaluated?: boolean
  analysisNotes?: string
  generatedText?: string // New field for synthetic data
}

// LocalStorage keys
const SESSIONS_KEY = "anonymization-sessions"
const VERSIONS_KEY = "solution-versions"

// Generate unique ID
export function generateId(): string {
  return `session-${Date.now()}-${Math.random().toString(36).substring(2, 9)}`
}

export function getSolutionVersions(): SolutionVersion[] {
  if (typeof window === "undefined") return []
  const data = localStorage.getItem(VERSIONS_KEY)
  if (!data) return getDefaultVersions()
  try {
    const versions = JSON.parse(data)
    return versions.map((v: SolutionVersion) => ({
      ...v,
      createdAt: new Date(v.createdAt),
    }))
  } catch {
    return getDefaultVersions()
  }
}

function getDefaultVersions(): SolutionVersion[] {
  return [
    {
      id: "v1-baseline",
      name: "Baseline",
      version: "1.0.0",
      description: "Podstawowy model regex",
      createdAt: new Date(),
    },
  ]
}

export function saveSolutionVersion(version: Omit<SolutionVersion, "id" | "createdAt">): SolutionVersion {
  const versions = getSolutionVersions()
  const newVersion: SolutionVersion = {
    ...version,
    id: `v-${Date.now()}`,
    createdAt: new Date(),
  }
  versions.unshift(newVersion)
  localStorage.setItem(VERSIONS_KEY, JSON.stringify(versions))
  return newVersion
}

export function deleteSolutionVersion(id: string): boolean {
  const versions = getSolutionVersions()
  const filtered = versions.filter((v) => v.id !== id)
  if (filtered.length === versions.length) return false
  localStorage.setItem(VERSIONS_KEY, JSON.stringify(filtered))
  return true
}

// Get all sessions
export function getSessions(): AnonymizationSession[] {
  if (typeof window === "undefined") return []
  const data = localStorage.getItem(SESSIONS_KEY)
  if (!data) return []
  try {
    const sessions = JSON.parse(data)
    return sessions.map((s: AnonymizationSession) => ({
      ...s,
      createdAt: new Date(s.createdAt),
      updatedAt: new Date(s.updatedAt),
      solutionVersion: s.solutionVersion
        ? { ...s.solutionVersion, createdAt: new Date(s.solutionVersion.createdAt) }
        : undefined,
    }))
  } catch {
    return []
  }
}

export function saveSession(
  session: Omit<AnonymizationSession, "id" | "createdAt" | "updatedAt">,
): AnonymizationSession {
  const sessions = getSessions()
  const newSession: AnonymizationSession = {
    ...session,
    id: generateId(),
    createdAt: new Date(),
    updatedAt: new Date(),
  }
  sessions.unshift(newSession)
  localStorage.setItem(SESSIONS_KEY, JSON.stringify(sessions))
  return newSession
}

// Update session
export function updateSession(id: string, updates: Partial<AnonymizationSession>): AnonymizationSession | null {
  const sessions = getSessions()
  const index = sessions.findIndex((s) => s.id === id)
  if (index === -1) return null

  sessions[index] = {
    ...sessions[index],
    ...updates,
    updatedAt: new Date(),
  }
  localStorage.setItem(SESSIONS_KEY, JSON.stringify(sessions))
  return sessions[index]
}

// Delete session
export function deleteSession(id: string): boolean {
  const sessions = getSessions()
  const filtered = sessions.filter((s) => s.id !== id)
  if (filtered.length === sessions.length) return false
  localStorage.setItem(SESSIONS_KEY, JSON.stringify(filtered))
  return true
}

// Get single session
export function getSession(id: string): AnonymizationSession | null {
  const sessions = getSessions()
  return sessions.find((s) => s.id === id) || null
}

export function getSessionsByVersion(versionId: string): AnonymizationSession[] {
  return getSessions().filter((s) => s.solutionVersion?.id === versionId)
}

export function getVersionStats(versionId: string): {
  total: number
  evaluated: number
  avgPrecision: number
  avgRecall: number
  avgF1: number
} {
  const sessions = getSessionsByVersion(versionId)
  const evaluated = sessions.filter((s) => s.isEvaluated && s.evaluation)

  const avgPrecision =
    evaluated.length > 0 ? evaluated.reduce((acc, s) => acc + (s.evaluation?.precision || 0), 0) / evaluated.length : 0

  const avgRecall =
    evaluated.length > 0 ? evaluated.reduce((acc, s) => acc + (s.evaluation?.recall || 0), 0) / evaluated.length : 0

  const avgF1 =
    evaluated.length > 0 ? evaluated.reduce((acc, s) => acc + (s.evaluation?.f1Score || 0), 0) / evaluated.length : 0

  return {
    total: sessions.length,
    evaluated: evaluated.length,
    avgPrecision,
    avgRecall,
    avgF1,
  }
}
