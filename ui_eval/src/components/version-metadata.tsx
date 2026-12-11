"use client"

import { Badge } from "@/components/ui/badge"
import { Textarea } from "@/components/ui/textarea"
import { Label } from "@/components/ui/label"
import { GitBranch, FileText } from "lucide-react"
import type { SolutionVersion } from "@/lib/session-storage"

interface VersionMetadataProps {
  version: SolutionVersion | null
  notes: string
  onNotesChange: (notes: string) => void
}

export function VersionMetadata({ version, notes, onNotesChange }: VersionMetadataProps) {
  return (
    <div className="space-y-3 p-4 border rounded-lg bg-muted/30">
      <div className="flex items-center gap-3 flex-wrap">
        <div className="flex items-center gap-2 text-sm text-muted-foreground">
          <GitBranch className="h-4 w-4" />
          <span>Wersja:</span>
        </div>
        {version ? (
          <Badge variant="secondary" className="font-mono">
            {version.name} v{version.version}
          </Badge>
        ) : (
          <Badge variant="outline" className="text-muted-foreground">
            Nieokreslona
          </Badge>
        )}
        {version?.description && (
          <span className="text-xs text-muted-foreground hidden sm:inline">— {version.description}</span>
        )}
      </div>

      <div className="space-y-2">
        <Label className="flex items-center gap-2 text-sm">
          <FileText className="h-4 w-4" />
          Notatki analizy
        </Label>
        <Textarea
          placeholder="Dodaj notatki dotyczace tej sesji anonimizacji..."
          value={notes}
          onChange={(e) => onNotesChange(e.target.value)}
          className="min-h-[80px] text-sm resize-none"
        />
      </div>
    </div>
  )
}
