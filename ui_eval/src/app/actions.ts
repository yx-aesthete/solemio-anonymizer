'use server'

import { exec } from 'child_process';
import { promisify } from 'util';
import path from 'path';
import * as db from '@/lib/db';
import { AnonymizationSession, SolutionVersion } from '@/lib/session-storage';

const execAsync = promisify(exec);

// Path to the python project root, relative to ui_eval
const PYTHON_ROOT = path.resolve(process.cwd(), '..');

async function runPythonCommand(command: string): Promise<string> {
    const fullCommand = `cd "${PYTHON_ROOT}" && ./venv/bin/python main.py ${command} --format json`;
    const { stdout, stderr } = await execAsync(fullCommand);
    
    if (stderr) {
        console.warn('Python stderr:', stderr);
    }
    
    // Try parsing JSON
    try {
        // Try to parse the whole output first
        return JSON.parse(stdout.trim());
    } catch (e) {
        // Fallback: parse last line
        const lines = stdout.trim().split('\n');
        const lastLine = lines[lines.length - 1];
        try {
            return JSON.parse(lastLine);
        } catch (e2) {
             console.error('Failed to parse Python JSON output:', stdout);
             throw new Error(`Invalid response from engine. Output: ${stdout.substring(0, 100)}...`);
        }
    }
}

export async function anonymizeTextAction(text: string): Promise<{ anonymized: string; detectedTokens: string[] }> {
  try {
    const escapedText = text.replace(/'/g, "'\\''");
    const result: any = await runPythonCommand(`anonymize --input '${escapedText}' --engine herbert`);

    if (result.status === 'error') {
        throw new Error(result.error || 'Unknown error from anonymizer');
    }

    const outputText = result.output || "";
    
    // Strip <AVOID> tags for UI display
    // We keep them in the outputText that is sent to the client, BUT we rely on the client component to hide them
    // OR we strip them here but then Generator won't get them if we just send this back.
    // The current architecture is: UI calls anonymize -> gets text -> user edits/views -> user calls generate with THAT text.
    // So we MUST send <AVOID> to the client. The client component (FullscreenReader) is already hiding them.
    // But the main page text area might show them?
    // Ideally we should strip them here and use a different mechanism, but given constraints,
    // we rely on the client to handle the display. 
    // Wait, the user explicitly said "problem 1 tekst zanonimizowany posiada taki avoid".
    // This implies the user SEES them and doesn't want to.
    // If I strip them here, the Generator won't get them.
    
    // Let's try to satisfy the requirement:
    // 1. Anonymizer returns clean text (already done in python engine).
    // 2. Generator re-derives avoid hints from original text + anonymized text.
    
    // So we don't need to strip anything because Python engine (Anonymizer) NO LONGER adds them!
    // I removed _add_avoid_hints from Anonymizer.anonymize in previous step.
    
    // Extract tokens from output (e.g. [name], [city])
    const tokenRegex = /\[([a-z-]+)\]/g;
    const tokens = new Set<string>();
    let match;
    while ((match = tokenRegex.exec(outputText)) !== null) {
      tokens.add(`[${match[1]}]`); // Use [tag] format
    }
    
    return {
      anonymized: outputText,
      detectedTokens: Array.from(tokens),
    };
  } catch (error: any) {
    console.error('Anonymization failed:', error);
    throw new Error(`Failed to anonymize text: ${error.message}`);
  }
}

export async function generateTextAction(text: string, originalText: string): Promise<string> {
    try {
        const escapedText = text.replace(/'/g, "'\\''");
        const escapedOriginal = originalText ? originalText.replace(/'/g, "'\\''") : "";
        
        // Pass original text to generator for AVOID context
        const command = escapedOriginal 
            ? `generate --input '${escapedText}' --original '${escapedOriginal}'`
            : `generate --input '${escapedText}'`;
            
        const result: any = await runPythonCommand(command);

        if (result.status === 'error') {
            throw new Error(result.error || 'Unknown error from generator');
        }

        return result.output || "";
    } catch (error: any) {
        console.error('Generation failed:', error);
        throw new Error(`Failed to generate text: ${error.message}`);
    }
}

export async function getProjectVersionAction(): Promise<string> {
  try {
    const command = `cd "${PYTHON_ROOT}" && ./venv/bin/python -c "from src import __version__; print(__version__)"`;
    const { stdout } = await execAsync(command);
    return stdout.trim();
  } catch (error) {
    console.error('Failed to get version:', error);
    return '0.0.0';
  }
}

// Database Actions
export async function getSessionsAction() {
  return db.getSessions();
}

export async function saveSessionAction(session: Omit<AnonymizationSession, 'id' | 'createdAt' | 'updatedAt'>) {
  return db.saveSession(session);
}

export async function updateSessionAction(id: string, updates: Partial<AnonymizationSession>) {
  return db.updateSession(id, updates);
}

export async function deleteSessionAction(id: string) {
  return db.deleteSession(id);
}

export async function syncVersionAction() {
    const versionStr = await getProjectVersionAction();
    const versions = await db.getVersions();
    
    const existing = versions.find(v => v.version === versionStr);
    if (!existing) {
        // Create new version entry if it doesn't exist
        const newVersion: SolutionVersion = {
            id: `v-${versionStr.replace(/\./g, '-')}`,
            name: 'HerBERT v2 (Hybrid)',
            version: versionStr,
            description: 'Auto-synced from project',
            createdAt: new Date()
        };
        await db.saveVersion(newVersion);
        return newVersion;
    }
    return existing;
}

export async function getVersionsAction() {
    // Ensure we have the current project version in DB
    await syncVersionAction();
    return db.getVersions();
}
