"use client"

import { useState } from "react"
import { Button } from "@/components/ui/button"
import { ScrollArea } from "@/components/ui/scroll-area"
import { Input } from "@/components/ui/input"
import { Badge } from "@/components/ui/badge"
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { History, Trash2, FileText, Plus, Search, CheckCircle2, Circle, Tag } from "lucide-react"
import type { AnonymizationSession, SolutionVersion } from "@/lib/session-storage"

interface SessionSidebarProps {
  sessions: AnonymizationSession[]
  currentSessionId: string | null
  onSelectSession: (session: AnonymizationSession) => void
  onNewSession: () => void
  onDeleteSession: (id: string) => void
  versions: SolutionVersion[]
  selectedVersionFilter: string | null
  onVersionFilterChange: (versionId: string | null) => void
}

export function SessionSidebar({
  sessions,
  currentSessionId,
  onSelectSession,
  onNewSession,
  onDeleteSession,
  versions,
  selectedVersionFilter,
  onVersionFilterChange,
}: SessionSidebarProps) {
  const [searchQuery, setSearchQuery] = useState("")
  const [deleteId, setDeleteId] = useState<string | null>(null)
  const [showEvaluatedOnly, setShowEvaluatedOnly] = useState(false)

  const filteredSessions = sessions.filter((s) => {
    const matchesSearch =
      s.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      s.inputText.toLowerCase().includes(searchQuery.toLowerCase()) ||
      s.tags?.some((t) => t.toLowerCase().includes(searchQuery.toLowerCase()))
    const matchesVersion = !selectedVersionFilter || s.solutionVersion?.id === selectedVersionFilter
    const matchesEvaluated = !showEvaluatedOnly || s.isEvaluated
    return matchesSearch && matchesVersion && matchesEvaluated
  })

  const formatDate = (date: Date) => {
    return new Intl.DateTimeFormat("pl-PL", {
      day: "2-digit",
      month: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
    }).format(date)
  }

  return (
    <div className="flex flex-col h-full border-r bg-background">
      <div className="p-4 border-b space-y-3">
        <div className="flex items-center gap-2">
          <History className="h-5 w-5 text-muted-foreground" />
          <h2 className="font-semibold">Historia sesji</h2>
        </div>
        <Button onClick={onNewSession} className="w-full" size="sm">
          <Plus className="h-4 w-4 mr-2" />
          Nowa sesja
        </Button>
        <div className="relative">
          <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
          <Input
            placeholder="Szukaj..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="pl-8 h-9"
          />
        </div>

        <Select
          value={selectedVersionFilter || "all"}
          onValueChange={(v) => onVersionFilterChange(v === "all" ? null : v)}
        >
          <SelectTrigger className="h-9">
            <SelectValue placeholder="Filtruj wg wersji" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">Wszystkie wersje</SelectItem>
            {versions.map((v) => (
              <SelectItem key={v.id} value={v.id}>
                {v.name} ({v.version})
              </SelectItem>
            ))}
          </SelectContent>
        </Select>

        <Button
          variant={showEvaluatedOnly ? "secondary" : "ghost"}
          size="sm"
          className="w-full justify-start"
          onClick={() => setShowEvaluatedOnly(!showEvaluatedOnly)}
        >
          <CheckCircle2 className="h-4 w-4 mr-2" />
          Tylko ocenione ({sessions.filter((s) => s.isEvaluated).length})
        </Button>
      </div>

      <ScrollArea className="flex-1">
        <div className="p-2 space-y-1">
          {filteredSessions.length === 0 ? (
            <div className="text-center py-8 text-muted-foreground text-sm">
              {sessions.length === 0 ? "Brak zapisanych sesji" : "Nie znaleziono sesji"}
            </div>
          ) : (
            filteredSessions.map((session) => (
              <div
                key={session.id}
                className={`group relative rounded-md transition-colors ${
                  currentSessionId === session.id ? "bg-accent" : "hover:bg-muted"
                }`}
              >
                <button onClick={() => onSelectSession(session)} className="w-full text-left p-3 pr-10">
                  <div className="flex items-start gap-2">
                    <FileText className="h-4 w-4 mt-0.5 shrink-0 text-muted-foreground" />
                    <div className="min-w-0 flex-1">
                      <div className="flex items-center gap-1.5">
                        <p className="font-medium text-sm truncate">{session.name}</p>
                        {session.isEvaluated ? (
                          <CheckCircle2 className="h-3.5 w-3.5 text-green-500 shrink-0" />
                        ) : (
                          <Circle className="h-3.5 w-3.5 text-muted-foreground/50 shrink-0" />
                        )}
                      </div>
                      <p className="text-xs text-muted-foreground line-clamp-2 mt-0.5 break-words">
                        {session.inputText}
                      </p>
                      {session.solutionVersion && (
                        <Badge variant="outline" className="text-[10px] px-1.5 py-0 mt-1">
                          {session.solutionVersion.name} {session.solutionVersion.version}
                        </Badge>
                      )}
                      {session.tags && session.tags.length > 0 && (
                        <div className="flex items-center gap-1 mt-1 flex-wrap">
                          <Tag className="h-3 w-3 text-muted-foreground" />
                          {session.tags.slice(0, 2).map((tag) => (
                            <span key={tag} className="text-[10px] text-muted-foreground">
                              {tag}
                            </span>
                          ))}
                        </div>
                      )}
                      <p className="text-xs text-muted-foreground mt-1">{formatDate(session.updatedAt)}</p>
                    </div>
                  </div>
                </button>
                <Button
                  variant="ghost"
                  size="icon"
                  className="absolute right-1 top-1/2 -translate-y-1/2 h-8 w-8 opacity-0 group-hover:opacity-100 transition-opacity"
                  onClick={(e) => {
                    e.stopPropagation()
                    setDeleteId(session.id)
                  }}
                >
                  <Trash2 className="h-4 w-4 text-destructive" />
                </Button>
              </div>
            ))
          )}
        </div>
      </ScrollArea>

      <AlertDialog open={!!deleteId} onOpenChange={() => setDeleteId(null)}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Usunac sesje?</AlertDialogTitle>
            <AlertDialogDescription>
              Ta operacja jest nieodwracalna. Sesja zostanie trwale usunieta.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Anuluj</AlertDialogCancel>
            <AlertDialogAction
              onClick={() => {
                if (deleteId) {
                  onDeleteSession(deleteId)
                  setDeleteId(null)
                }
              }}
              className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
            >
              Usun
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  )
}
