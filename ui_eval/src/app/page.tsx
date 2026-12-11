"use client"

import { useState, useEffect } from "react"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Textarea } from "@/components/ui/textarea"
import { Badge } from "@/components/ui/badge"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog"
import { Sheet, SheetContent, SheetTrigger } from "@/components/ui/sheet"
import {
  Shield,
  ArrowRight,
  Copy,
  Check,
  RotateCcw,
  Save,
  Menu,
  PanelLeftClose,
  PanelLeft,
  Tag,
  X,
  Maximize2,
  Download,
  RefreshCw,
} from "lucide-react"
import { SessionSidebar } from "@/components/session-sidebar"
import { VersionMetadata } from "@/components/version-metadata"
import { FullscreenReader } from "@/components/fullscreen-reader"
import type { AnonymizationSession, SolutionVersion } from "@/lib/session-storage"
import { 
  anonymizeTextAction, 
  generateTextAction,
  getSessionsAction, 
  saveSessionAction, 
  updateSessionAction, 
  deleteSessionAction, 
  getVersionsAction 
} from "@/app/actions"

// Token categories based on PLLuM requirements
const TOKEN_CATEGORIES = {
  "[name]": { label: "Imie", color: "bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200" },
  "[surname]": { label: "Nazwisko", color: "bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200" },
  "[pesel]": { label: "PESEL", color: "bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200" },
  "[address]": { label: "Adres", color: "bg-amber-100 text-amber-800 dark:bg-amber-900 dark:text-amber-200" },
  "[city]": { label: "Miasto", color: "bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200" },
  "[email]": { label: "E-mail", color: "bg-purple-100 text-purple-800 dark:bg-purple-900 dark:text-purple-200" },
  "[phone]": { label: "Telefon", color: "bg-pink-100 text-pink-800 dark:bg-pink-900 dark:text-pink-200" },
  "[date]": { label: "Data", color: "bg-orange-100 text-orange-800 dark:bg-orange-900 dark:text-orange-200" },
  "[date-of-birth]": {
    label: "Data urodzenia",
    color: "bg-orange-100 text-orange-800 dark:bg-orange-900 dark:text-orange-200",
  },
  "[age]": { label: "Wiek", color: "bg-cyan-100 text-cyan-800 dark:bg-cyan-900 dark:text-cyan-200" },
  "[company]": { label: "Firma", color: "bg-indigo-100 text-indigo-800 dark:bg-indigo-900 dark:text-indigo-200" },
  "[bank-account]": {
    label: "Konto bankowe",
    color: "bg-emerald-100 text-emerald-800 dark:bg-emerald-900 dark:text-emerald-200",
  },
  "[document-number]": {
    label: "Nr dokumentu",
    color: "bg-rose-100 text-rose-800 dark:bg-rose-900 dark:text-rose-200",
  },
  "[health]": { label: "Dane zdrowotne", color: "bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200" },
  "[relative]": {
    label: "Relacja rodzinna",
    color: "bg-violet-100 text-violet-800 dark:bg-violet-900 dark:text-violet-200",
  },
  "[username]": { label: "Login", color: "bg-slate-100 text-slate-800 dark:bg-slate-900 dark:text-slate-200" },
  "[job-title]": { label: "Stanowisko", color: "bg-teal-100 text-teal-800 dark:bg-teal-900 dark:text-teal-200" },
  "[school-name]": { label: "Szkola", color: "bg-lime-100 text-lime-800 dark:bg-lime-900 dark:text-lime-200" },
  "[sex]": { label: "Plec", color: "bg-rose-100 text-rose-800 dark:bg-rose-900 dark:text-rose-200" },
  "[religion]": { label: "Wyznanie", color: "bg-indigo-50 text-indigo-800 dark:bg-indigo-900 dark:text-indigo-200" },
  "[political-view]": { label: "P. polityczne", color: "bg-gray-100 text-gray-800 dark:bg-gray-800 dark:text-gray-200" },
  "[ethnicity]": { label: "Etnicznosc", color: "bg-orange-50 text-orange-800 dark:bg-orange-900 dark:text-orange-200" },
  "[sexual-orientation]": { label: "Orientacja", color: "bg-pink-50 text-pink-800 dark:bg-pink-900 dark:text-pink-200" },
  "[credit-card-number]": { label: "Nr karty", color: "bg-emerald-50 text-emerald-800 dark:bg-emerald-900 dark:text-emerald-200" },
  "[secret]": { label: "Sekret", color: "bg-red-50 text-red-800 dark:bg-red-900 dark:text-red-200" },
}

// Helper to revive dates from JSON/Server Actions
function reviveSessionDates(session: any): AnonymizationSession {
  return {
    ...session,
    createdAt: new Date(session.createdAt),
    updatedAt: new Date(session.updatedAt),
    solutionVersion: session.solutionVersion
      ? { ...session.solutionVersion, createdAt: new Date(session.solutionVersion.createdAt) }
      : undefined,
  }
}

export default function HomePage() {
  const [inputText, setInputText] = useState("")
  const [outputText, setOutputText] = useState("")
  const [detectedTokens, setDetectedTokens] = useState<string[]>([])
  const [isProcessing, setIsProcessing] = useState(false)
  const [isGenerating, setIsGenerating] = useState(false)
  const [generatedText, setGeneratedText] = useState("")
  const [copied, setCopied] = useState(false)

  const [sessions, setSessions] = useState<AnonymizationSession[]>([])
  const [currentSessionId, setCurrentSessionId] = useState<string | null>(null)
  const [showSaveDialog, setShowSaveDialog] = useState(false)
  const [sessionName, setSessionName] = useState("")
  const [sidebarOpen, setSidebarOpen] = useState(true)
  const [mobileSheetOpen, setMobileSheetOpen] = useState(false)

  const [versions, setVersions] = useState<SolutionVersion[]>([])
  const [currentVersion, setCurrentVersion] = useState<SolutionVersion | null>(null)
  const [analysisNotes, setAnalysisNotes] = useState("")
  const [tags, setTags] = useState<string[]>([])
  const [tagInput, setTagInput] = useState("")

  const [fullscreenOpen, setFullscreenOpen] = useState(false)

  // Load sessions and versions on mount
  useEffect(() => {
    const loadData = async () => {
      try {
        const [loadedSessions, loadedVersions] = await Promise.all([
          getSessionsAction(),
          getVersionsAction()
        ]);
        
        setSessions(loadedSessions.map(reviveSessionDates));
        
        // Revive version dates
        const revivedVersions = loadedVersions.map((v: any) => ({
             ...v,
             createdAt: new Date(v.createdAt)
        }));
        setVersions(revivedVersions);
        
        if (revivedVersions.length > 0) {
          setCurrentVersion(revivedVersions[0]);
        }
      } catch (error) {
        console.error("Failed to load data:", error);
      }
    };
    loadData();
  }, [])

  const handleAnonymize = async () => {
    if (!inputText.trim()) return

    setIsProcessing(true)
    try {
        const { anonymized, detectedTokens: tokens } = await anonymizeTextAction(inputText)
        setOutputText(anonymized)
        setDetectedTokens(tokens)
        
        // Auto-generate synthetic data
        setIsGenerating(true);
        try {
            const synthetic = await generateTextAction(anonymized, inputText);
            setGeneratedText(synthetic);
        } catch (genErr) {
            console.error("Generation failed", genErr);
        } finally {
            setIsGenerating(false);
        }
        
    } catch (err) {
        console.error("Anonymization failed", err);
    } finally {
        setIsProcessing(false)
    }
  }

  const handleGenerate = async () => {
    if (!outputText.trim()) return;

    setIsGenerating(true);
    try {
        // We assume inputText is the original text
        const synthetic = await generateTextAction(outputText, inputText);
        setGeneratedText(synthetic);
    } catch (err) {
        console.error("Generation failed", err);
    } finally {
        setIsGenerating(false);
    }
  }

  const handleCopy = async (text: string) => {
    await navigator.clipboard.writeText(text)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  const handleReset = () => {
    setInputText("")
    setOutputText("")
    setGeneratedText("")
    setDetectedTokens([])
    setCurrentSessionId(null)
    setAnalysisNotes("")
    setTags([])
  }

  const handleSaveSession = async () => {
    if (!sessionName.trim() || !inputText.trim()) return

    const sessionData = {
      name: sessionName,
      inputText,
      outputText,
      detectedTokens,
      solutionVersion: currentVersion || undefined,
      analysisNotes,
      tags,
      generatedText, // Save generated text
    }

    try {
        if (currentSessionId) {
            await updateSessionAction(currentSessionId, sessionData)
        } else {
            const newSession = await saveSessionAction(sessionData)
            setCurrentSessionId(newSession.id)
        }

        const updatedSessions = await getSessionsAction()
        setSessions(updatedSessions.map(reviveSessionDates))
        setShowSaveDialog(false)
        setSessionName("")
    } catch (error) {
        console.error("Failed to save session:", error)
    }
  }

  const handleSelectSession = (session: AnonymizationSession) => {
    setInputText(session.inputText)
    setOutputText(session.outputText)
    setDetectedTokens(session.detectedTokens)
    setGeneratedText(session.generatedText || "") // Load generated text
    setCurrentSessionId(session.id)
    setCurrentVersion(session.solutionVersion || null)
    setAnalysisNotes(session.analysisNotes || "")
    setTags(session.tags || [])
    setMobileSheetOpen(false)
  }

  const handleDeleteSession = async (id: string) => {
    await deleteSessionAction(id)
    const updatedSessions = await getSessionsAction()
    setSessions(updatedSessions.map(reviveSessionDates))
    if (currentSessionId === id) {
      handleReset()
    }
  }

  const handleNewSession = () => {
    handleReset()
    setMobileSheetOpen(false)
  }

  const addTag = () => {
    if (tagInput.trim() && !tags.includes(tagInput.trim())) {
      setTags([...tags, tagInput.trim()])
      setTagInput("")
    }
  }

  const removeTag = (tag: string) => {
    setTags(tags.filter((t) => t !== tag))
  }
  
  const handleExport = () => {
    let dataToExport;
    
    if (currentSessionId) {
        const session = sessions.find(s => s.id === currentSessionId);
        if (session) {
            dataToExport = {
                exportType: "single_session",
                exportedAt: new Date().toISOString(),
                session: {
                    ...session,
                    analysisNotes: analysisNotes,
                    generatedText: generatedText // Include if available in state
                }
            };
        }
    } else {
        dataToExport = {
            exportType: "all_sessions",
            exportedAt: new Date().toISOString(),
            count: sessions.length,
            sessions: sessions
        };
    }

    if (!dataToExport) return;

    const blob = new Blob([JSON.stringify(dataToExport, null, 2)], { type: "application/json" })
    const url = URL.createObjectURL(blob)
    const a = document.createElement("a")
    a.href = url
    a.download = `eval_export_${new Date().toISOString().split('T')[0]}.json`
    document.body.appendChild(a)
    a.click()
    document.body.removeChild(a)
    URL.revokeObjectURL(url)
  }

  const renderHighlightedText = (text: string) => {
    const tokenPattern = /(\[[a-z-]+\])/g
    const parts = text.split(tokenPattern)

    return parts.map((part, index) => {
      const tokenInfo = TOKEN_CATEGORIES[part as keyof typeof TOKEN_CATEGORIES]
      if (tokenInfo) {
        return (
          <span key={index} className={`inline-block px-1.5 py-0.5 rounded text-xs font-medium ${tokenInfo.color}`}>
            {part}
          </span>
        )
      }
      return <span key={index}>{part}</span>
    })
  }

  const sidebarContent = (
    <SessionSidebar
      sessions={sessions}
      currentSessionId={currentSessionId}
      onSelectSession={handleSelectSession}
      onNewSession={handleNewSession}
      onDeleteSession={handleDeleteSession}
      versions={versions}
      selectedVersionFilter={null}
      onVersionFilterChange={() => {}}
    />
  )

  return (
    <div className="flex h-screen bg-muted/40">
      <FullscreenReader
        inputText={inputText}
        outputText={outputText}
        detectedTokens={detectedTokens}
        isOpen={fullscreenOpen}
        onClose={() => setFullscreenOpen(false)}
        generatedText={generatedText}
      />

      {sidebarOpen && <div className="hidden lg:block w-72 shrink-0">{sidebarContent}</div>}

      <div className="flex-1 flex flex-col min-w-0">
        <header className="sticky top-0 z-10 bg-background border-b">
          <div className="flex h-14 items-center px-4 gap-4">
            <Sheet open={mobileSheetOpen} onOpenChange={setMobileSheetOpen}>
              <SheetTrigger asChild>
                <Button variant="ghost" size="icon" className="lg:hidden">
                  <Menu className="h-5 w-5" />
                </Button>
              </SheetTrigger>
              <SheetContent side="left" className="p-0 w-72">
                {sidebarContent}
              </SheetContent>
            </Sheet>

            <Button variant="ghost" size="icon" onClick={() => setSidebarOpen(!sidebarOpen)} className="hidden lg:flex">
              {sidebarOpen ? <PanelLeftClose className="h-5 w-5" /> : <PanelLeft className="h-5 w-5" />}
            </Button>

            <div className="flex items-center gap-2">
              <Shield className="h-5 w-5" />
              <span className="font-semibold">Dane bez twarzy</span>
            </div>

            <div className="ml-auto flex items-center gap-2">
              {outputText && (
                <Button variant="outline" size="sm" onClick={() => setFullscreenOpen(true)} title="Tryb pelnoekranowy">
                  <Maximize2 className="h-4 w-4 mr-2" />
                  <span className="hidden sm:inline">Pelny ekran</span>
                </Button>
              )}
               <Button
                variant="outline"
                size="sm"
                onClick={handleExport}
                title="Eksportuj dane i notatki"
              >
                <Download className="h-4 w-4 mr-2" />
                <span className="hidden sm:inline">Eksport</span>
              </Button>
              <Button
                variant="outline"
                size="sm"
                onClick={() => {
                  setSessionName(
                    currentSessionId
                      ? sessions.find((s) => s.id === currentSessionId)?.name || ""
                      : `Sesja ${new Date().toLocaleDateString("pl-PL")}`,
                  )
                  setShowSaveDialog(true)
                }}
                disabled={!inputText.trim()}
              >
                <Save className="h-4 w-4 mr-2" />
                Zapisz
              </Button>
            </div>
          </div>
        </header>

        <main className="flex-1 overflow-auto">
          <div className="container px-4 py-6 md:px-6 md:py-8">
            <div className="max-w-5xl mx-auto space-y-6">
              <div>
                <h1 className="text-2xl font-bold tracking-tight">Anonimizacja tekstu</h1>
                <p className="text-muted-foreground mt-1">Wykrywanie i maskowanie danych osobowych w tekstach</p>
              </div>

              <VersionMetadata version={currentVersion} notes={analysisNotes} onNotesChange={setAnalysisNotes} />

              <div className="grid gap-6 lg:grid-cols-3">
                <Card className="lg:col-span-1">
                  <CardHeader className="pb-3">
                  <div className="flex items-center justify-between">
                    <div>
                        <CardTitle className="text-base">Tekst wejsciowy</CardTitle>
                        <CardDescription>Wklej tekst zawierajacy dane do anonimizacji</CardDescription>
                    </div>
                  </div>
                  </CardHeader>
                  <CardContent className="space-y-4">
                    <Textarea
                      placeholder="Nazywam sie Jan Kowalski, moj PESEL to 90010112345. Mieszkam w Warszawie przy ulicy Dlugiej 5. Kontakt: jan.kowalski@email.pl, tel. 123 456 789."
                      value={inputText}
                      onChange={(e) => setInputText(e.target.value)}
                      className="min-h-[200px] resize-none font-mono text-sm"
                    />
                    <div className="flex gap-2">
                      <Button 
                        onClick={handleAnonymize} 
                        disabled={!inputText.trim() || isProcessing} 
                        className="flex-1 w-full bg-primary text-primary-foreground shadow hover:bg-primary/90 h-9"
                      >
                        {isProcessing ? (
                            <>
                                <RefreshCw className="mr-2 h-4 w-4 animate-spin" />
                                Przetwarzanie...
                            </>
                        ) : (
                            <>
                                <ArrowRight className="mr-2 h-4 w-4" />
                                Anonimizuj
                            </>
                        )}
                      </Button>
                      <Button variant="outline" onClick={handleReset} className="h-9 w-9 px-0">
                        <RotateCcw className="h-4 w-4" />
                      </Button>
                    </div>
                  </CardContent>
                </Card>

                <Card className="lg:col-span-1">
                  <CardHeader className="pb-3">
                    <div className="flex items-center justify-between">
                      <div>
                        <CardTitle className="text-base">Tekst zanonimizowany</CardTitle>
                        <CardDescription>Wynik z tokenami zastepczymi</CardDescription>
                      </div>
                      {outputText && (
                        <Button variant="ghost" size="sm" onClick={() => handleCopy(outputText)}>
                          {copied ? <Check className="h-4 w-4" /> : <Copy className="h-4 w-4" />}
                        </Button>
                      )}
                    </div>
                  </CardHeader>
                  <CardContent className="space-y-4">
                    <div className="min-h-[200px] p-3 rounded-md border bg-muted/50 font-mono text-sm whitespace-pre-wrap">
                      {outputText ? (
                        renderHighlightedText(outputText)
                      ) : (
                        <span className="text-muted-foreground">Zanonimizowany tekst pojawi sie tutaj...</span>
                      )}
                    </div>
                    {outputText && (
                        <Button 
                            onClick={handleGenerate} 
                            disabled={isGenerating}
                            className="w-full bg-primary text-primary-foreground shadow hover:bg-primary/90 h-9"
                        >
                            {isGenerating ? (
                                <>
                                    <RefreshCw className="mr-2 h-4 w-4 animate-spin" />
                                    Generowanie...
                                </>
                            ) : (
                                <>
                                    <RefreshCw className="mr-2 h-4 w-4" />
                                    Generuj dane syntetyczne
                                </>
                            )}
                        </Button>
                    )}
                  </CardContent>
                </Card>

                <Card className="lg:col-span-1 border-green-200 dark:border-green-900 bg-green-50/30 dark:bg-green-900/5">
                    <CardHeader className="pb-3">
                        <div className="flex items-center justify-between">
                            <div>
                                <CardTitle className="text-base text-green-800 dark:text-green-300">Dane syntetyczne</CardTitle>
                                <CardDescription>Tekst uzupelniony nowymi danymi</CardDescription>
                            </div>
                            {generatedText && (
                                <Button variant="ghost" size="sm" onClick={() => handleCopy(generatedText)}>
                                    <Copy className="h-4 w-4" />
                                </Button>
                            )}
                        </div>
                    </CardHeader>
                    <CardContent className="space-y-4">
                        <div className="min-h-[200px] p-3 rounded-md border border-green-100 bg-white dark:bg-slate-950 font-mono text-sm whitespace-pre-wrap">
                            {generatedText ? (
                                renderHighlightedText(generatedText)
                            ) : (
                                <span className="text-muted-foreground italic">Kliknij "Generuj" aby stworzyc syntetyczna wersje tekstu...</span>
                            )}
                        </div>
                    </CardContent>
                </Card>
              </div>

              {/* Removed separate generated text card since it's now in the grid */}

              {detectedTokens.length > 0 && (
                <Card>
                  <CardHeader className="pb-3">
                    <CardTitle className="text-base">Wykryte kategorie danych</CardTitle>
                    <CardDescription>Typy danych osobowych znalezione w tekscie</CardDescription>
                  </CardHeader>
                  <CardContent>
                    <div className="flex flex-wrap gap-2">
                      {detectedTokens.map((token) => {
                        const info = TOKEN_CATEGORIES[token as keyof typeof TOKEN_CATEGORIES]
                        return info ? (
                          <Badge key={token} variant="secondary" className={info.color}>
                            {info.label} ({token})
                          </Badge>
                        ) : null
                      })}
                    </div>
                  </CardContent>
                </Card>
              )}

              <Card>
                <CardHeader className="pb-3">
                  <CardTitle className="text-base flex items-center gap-2">
                    <Tag className="h-4 w-4" />
                    Tagi sesji
                  </CardTitle>
                  <CardDescription>Dodaj tagi do organizacji sesji</CardDescription>
                </CardHeader>
                <CardContent className="space-y-3">
                  <div className="flex gap-2">
                    <Input
                      placeholder="Dodaj tag..."
                      value={tagInput}
                      onChange={(e) => setTagInput(e.target.value)}
                      onKeyDown={(e) => e.key === "Enter" && addTag()}
                      className="flex-1"
                    />
                    <Button variant="outline" onClick={addTag}>
                      Dodaj
                    </Button>
                  </div>
                  {tags.length > 0 && (
                    <div className="flex flex-wrap gap-2">
                      {tags.map((tag) => (
                        <Badge key={tag} variant="secondary" className="gap-1">
                          {tag}
                          <button onClick={() => removeTag(tag)} className="hover:text-destructive">
                            <X className="h-3 w-3" />
                          </button>
                        </Badge>
                      ))}
                    </div>
                  )}
                </CardContent>
              </Card>

              <Card>
                <CardHeader className="pb-3">
                  <CardTitle className="text-base">Obslugiwane kategorie</CardTitle>
                  <CardDescription>Lista rozpoznawanych typow danych wrazliwych</CardDescription>
                </CardHeader>
                <CardContent>
                  <div className="grid gap-2 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4">
                    {Object.entries(TOKEN_CATEGORIES).map(([token, info]) => (
                      <div key={token} className="flex items-center gap-2 text-sm">
                        <Badge variant="outline" className={`${info.color} text-xs`}>
                          {token}
                        </Badge>
                        <span className="text-muted-foreground">{info.label}</span>
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>
            </div>
          </div>
        </main>
      </div>

      <Dialog open={showSaveDialog} onOpenChange={setShowSaveDialog}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>{currentSessionId ? "Aktualizuj sesje" : "Zapisz sesje"}</DialogTitle>
            <DialogDescription>Nadaj nazwe sesji, aby latwo ja odnalezc pozniej</DialogDescription>
          </DialogHeader>
          <div className="space-y-4 py-4">
            <div className="space-y-2">
              <Label>Nazwa sesji</Label>
              <Input
                placeholder="np. Test dokumentu medycznego"
                value={sessionName}
                onChange={(e) => setSessionName(e.target.value)}
              />
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setShowSaveDialog(false)}>
              Anuluj
            </Button>
            <Button onClick={handleSaveSession} disabled={!sessionName.trim()}>
              {currentSessionId ? "Aktualizuj" : "Zapisz"}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  )
}
