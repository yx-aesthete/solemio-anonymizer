import fs from 'fs/promises';
import path from 'path';
import { AnonymizationSession, SolutionVersion } from './session-storage';

const DB_PATH = path.join(process.cwd(), 'db.json');

interface DatabaseSchema {
  sessions: AnonymizationSession[];
  versions: SolutionVersion[];
}

async function getDb(): Promise<DatabaseSchema> {
  try {
    const data = await fs.readFile(DB_PATH, 'utf-8');
    const parsed = JSON.parse(data);
    // Convert date strings back to Date objects
    parsed.sessions = parsed.sessions.map((s: any) => ({
        ...s,
        createdAt: new Date(s.createdAt),
        updatedAt: new Date(s.updatedAt),
        solutionVersion: s.solutionVersion ? {
            ...s.solutionVersion,
            createdAt: new Date(s.solutionVersion.createdAt)
        } : undefined
    }));
    parsed.versions = parsed.versions.map((v: any) => ({
        ...v,
        createdAt: new Date(v.createdAt)
    }));
    return parsed;
  } catch (error) {
    // If file doesn't exist or error, return default structure
    return { sessions: [], versions: [] };
  }
}

async function saveDb(data: DatabaseSchema): Promise<void> {
  await fs.writeFile(DB_PATH, JSON.stringify(data, null, 2), 'utf-8');
}

export async function getSessions(): Promise<AnonymizationSession[]> {
  const db = await getDb();
  return db.sessions;
}

export async function saveSession(session: Omit<AnonymizationSession, 'id' | 'createdAt' | 'updatedAt'>): Promise<AnonymizationSession> {
  const db = await getDb();
  const newSession: AnonymizationSession = {
    ...session,
    id: `session-${Date.now()}-${Math.random().toString(36).substring(2, 9)}`,
    createdAt: new Date(),
    updatedAt: new Date(),
  };
  db.sessions.unshift(newSession);
  await saveDb(db);
  return newSession;
}

export async function updateSession(id: string, updates: Partial<AnonymizationSession>): Promise<AnonymizationSession | null> {
  const db = await getDb();
  const index = db.sessions.findIndex((s) => s.id === id);
  if (index === -1) return null;

  db.sessions[index] = {
    ...db.sessions[index],
    ...updates,
    updatedAt: new Date(),
  };
  await saveDb(db);
  return db.sessions[index];
}

export async function deleteSession(id: string): Promise<boolean> {
  const db = await getDb();
  const initialLength = db.sessions.length;
  db.sessions = db.sessions.filter((s) => s.id !== id);
  if (db.sessions.length === initialLength) return false;
  await saveDb(db);
  return true;
}

export async function getVersions(): Promise<SolutionVersion[]> {
    const db = await getDb();
    if (db.versions.length === 0) {
        // Return default versions if empty, but don't save unless requested?
        // Or we can save the default ones.
        return []; 
    }
    return db.versions;
}

export async function saveVersion(version: SolutionVersion): Promise<void> {
    const db = await getDb();
    // Check if exists
    const exists = db.versions.some(v => v.id === version.id);
    if (!exists) {
        db.versions.unshift(version);
        await saveDb(db);
    }
}

