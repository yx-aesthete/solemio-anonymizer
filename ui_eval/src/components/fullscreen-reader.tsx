"use client"

import type React from "react"

import { useEffect, useRef, useState, useCallback, useMemo } from "react"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { X, ZoomIn, ZoomOut, Maximize2, ChevronLeft, ChevronRight } from "lucide-react"

interface TokenInfo {
  label: string
  color: string
}

const TOKEN_CATEGORIES: Record<string, TokenInfo> = {
  "[name]": { label: "Imie", color: "bg-blue-500/20 text-blue-300 border-blue-500" },
  "[surname]": { label: "Nazwisko", color: "bg-blue-500/20 text-blue-300 border-blue-500" },
  "[pesel]": { label: "PESEL", color: "bg-red-500/20 text-red-300 border-red-500" },
  "[address]": { label: "Adres", color: "bg-amber-500/20 text-amber-300 border-amber-500" },
  "[city]": { label: "Miasto", color: "bg-green-500/20 text-green-300 border-green-500" },
  "[email]": { label: "E-mail", color: "bg-purple-500/20 text-purple-300 border-purple-500" },
  "[phone]": { label: "Telefon", color: "bg-pink-500/20 text-pink-300 border-pink-500" },
  "[date]": { label: "Data", color: "bg-orange-500/20 text-orange-300 border-orange-500" },
  "[date-of-birth]": { label: "Data urodzenia", color: "bg-orange-500/20 text-orange-300 border-orange-500" },
  "[age]": { label: "Wiek", color: "bg-cyan-500/20 text-cyan-300 border-cyan-500" },
  "[company]": { label: "Firma", color: "bg-indigo-500/20 text-indigo-300 border-indigo-500" },
  "[bank-account]": { label: "Konto bankowe", color: "bg-emerald-500/20 text-emerald-300 border-emerald-500" },
  "[document-number]": { label: "Nr dokumentu", color: "bg-rose-500/20 text-rose-300 border-rose-500" },
  "[health]": { label: "Dane zdrowotne", color: "bg-red-500/20 text-red-300 border-red-500" },
  "[relative]": { label: "Relacja rodzinna", color: "bg-violet-500/20 text-violet-300 border-violet-500" },
  "[username]": { label: "Login", color: "bg-slate-500/20 text-slate-300 border-slate-500" },
  "[job-title]": { label: "Stanowisko", color: "bg-teal-500/20 text-teal-300 border-teal-500" },
  "[school-name]": { label: "Szkola", color: "bg-lime-500/20 text-lime-300 border-lime-500" },
  "[sex]": { label: "Plec", color: "bg-rose-500/20 text-rose-300 border-rose-500" },
  "[religion]": { label: "Wyznanie", color: "bg-indigo-500/20 text-indigo-300 border-indigo-500" },
  "[political-view]": { label: "P. polityczne", color: "bg-gray-500/20 text-gray-300 border-gray-500" },
  "[ethnicity]": { label: "Etnicznosc", color: "bg-orange-500/20 text-orange-300 border-orange-500" },
  "[sexual-orientation]": { label: "Orientacja", color: "bg-pink-500/20 text-pink-300 border-pink-500" },
  "[credit-card-number]": { label: "Nr karty", color: "bg-emerald-500/20 text-emerald-300 border-emerald-500" },
  "[secret]": { label: "Sekret", color: "bg-red-500/20 text-red-300 border-red-500" },
}

interface TextSegment {
  type: "text" | "token"
  content: string
  index: number
}

interface FullscreenReaderProps {
  inputText: string
  outputText: string
  detectedTokens: string[]
  isOpen: boolean
  onClose: () => void
  generatedText?: string
}

export function FullscreenReader({ inputText, outputText, detectedTokens, isOpen, onClose, generatedText }: FullscreenReaderProps) {
  const [fontSize, setFontSize] = useState(16)
  const [highlightedIndex, setHighlightedIndex] = useState<number | null>(null)
  const inputRef = useRef<HTMLDivElement>(null)
  const outputRef = useRef<HTMLDivElement>(null)
  const generatedRef = useRef<HTMLDivElement>(null)

  const outputSegments = useMemo((): TextSegment[] => {
    // Hide <AVOID> tags from UI but keep content structure
    const cleanOutput = outputText.replace(/<AVOID>.*?<\/AVOID>/g, "")
    
    const tokenPattern = /(\[[a-z-]+\])/g
    const parts = cleanOutput.split(tokenPattern)
    const segments: TextSegment[] = []
    let tokenIndex = 0

    parts.forEach((part) => {
      if (!part) return

      const isToken = /^\[[a-z-]+\]$/.test(part)
      if (isToken) {
        segments.push({
          type: "token",
          content: part,
          index: tokenIndex,
        })
        tokenIndex++
      } else {
        segments.push({
          type: "text",
          content: part,
          index: -1,
        })
      }
    })

    return segments
  }, [outputText])

  const tokenIndices = useMemo(() => {
    return outputSegments.filter((s) => s.type === "token").map((s) => s.index)
  }, [outputSegments])

  const handleScroll = useCallback((source: "input" | "output" | "generated") => {
    const refs = [inputRef, outputRef, generatedRef]
    const sourceRef = source === "input" ? inputRef : source === "output" ? outputRef : generatedRef
    
    if (sourceRef.current) {
      const scrollPercentage =
        sourceRef.current.scrollTop / (sourceRef.current.scrollHeight - sourceRef.current.clientHeight)
      
      refs.forEach(ref => {
        if (ref.current && ref !== sourceRef) {
           ref.current.scrollTop = scrollPercentage * (ref.current.scrollHeight - ref.current.clientHeight)
        }
      })
    }
  }, [])

  useEffect(() => {
    if (highlightedIndex !== null) {
      const elements = document.querySelectorAll(`[data-token-index="${highlightedIndex}"]`)
      elements.forEach((el) => {
        el.scrollIntoView({ behavior: "smooth", block: "center" })
      })
    }
  }, [highlightedIndex])

  useEffect(() => {
    if (!isOpen) return

    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        onClose()
        return
      }

      if (e.key === "+" || e.key === "=") {
        setFontSize((s) => Math.min(s + 2, 32))
        return
      }

      if (e.key === "-") {
        setFontSize((s) => Math.max(s - 2, 12))
        return
      }

      if (e.key === "ArrowRight" || e.key === "ArrowDown") {
        setHighlightedIndex((current) => {
          if (tokenIndices.length === 0) return current
          if (current === null) return tokenIndices[0]
          const currentPos = tokenIndices.indexOf(current)
          const nextPos = (currentPos + 1) % tokenIndices.length
          return tokenIndices[nextPos]
        })
        return
      }

      if (e.key === "ArrowLeft" || e.key === "ArrowUp") {
        setHighlightedIndex((current) => {
          if (tokenIndices.length === 0) return current
          if (current === null) return tokenIndices[tokenIndices.length - 1]
          const currentPos = tokenIndices.indexOf(current)
          const prevPos = (currentPos - 1 + tokenIndices.length) % tokenIndices.length
          return tokenIndices[prevPos]
        })
        return
      }
    }

    window.addEventListener("keydown", handleKeyDown)
    return () => window.removeEventListener("keydown", handleKeyDown)
  }, [isOpen, onClose, tokenIndices])

  const navigateToken = useCallback(
    (direction: "prev" | "next") => {
      if (tokenIndices.length === 0) return

      setHighlightedIndex((current) => {
        if (current === null) {
          return direction === "next" ? tokenIndices[0] : tokenIndices[tokenIndices.length - 1]
        }
        const currentPos = tokenIndices.indexOf(current)
        if (direction === "next") {
          const nextPos = (currentPos + 1) % tokenIndices.length
          return tokenIndices[nextPos]
        } else {
          const prevPos = (currentPos - 1 + tokenIndices.length) % tokenIndices.length
          return tokenIndices[prevPos]
        }
      })
    },
    [tokenIndices],
  )

  const renderOutputText = useCallback(() => {
    return outputSegments.map((segment, i) => {
      if (segment.type === "token") {
        const tokenInfo = TOKEN_CATEGORIES[segment.content]
        const isHighlighted = highlightedIndex === segment.index

        return (
          <span
            key={i}
            data-token-index={segment.index}
            onClick={() => setHighlightedIndex(segment.index)}
            className={`
              cursor-pointer px-1.5 py-0.5 rounded border transition-all duration-300
              ${tokenInfo?.color || "bg-yellow-500/20 text-yellow-300 border-yellow-500"}
              ${isHighlighted ? "ring-2 ring-white ring-offset-2 ring-offset-slate-900 scale-105" : "hover:opacity-80"}
            `}
          >
            {segment.content}
          </span>
        )
      }
      return <span key={i}>{segment.content}</span>
    })
  }, [outputSegments, highlightedIndex])

  if (!isOpen) return null

  return (
    <div className="fixed inset-0 z-50 bg-slate-950 flex flex-col">
      {/* Header */}
      <header className="flex items-center justify-between px-6 py-4 border-b border-slate-800 bg-slate-900/50 backdrop-blur">
        <div className="flex items-center gap-4">
          <Maximize2 className="h-5 w-5 text-slate-400" />
          <h2 className="text-lg font-semibold text-slate-100">Tryb pelnoekranowy</h2>
          <div className="flex items-center gap-2 ml-4">
            {detectedTokens.slice(0, 5).map((token) => {
              const info = TOKEN_CATEGORIES[token]
              return info ? (
                <Badge key={token} variant="outline" className={`${info.color} border text-xs`}>
                  {info.label}
                </Badge>
              ) : null
            })}
            {detectedTokens.length > 5 && (
              <Badge variant="outline" className="text-slate-400 border-slate-600">
                +{detectedTokens.length - 5}
              </Badge>
            )}
          </div>
        </div>

        <div className="flex items-center gap-2">
          {/* Token navigation */}
          <div className="flex items-center gap-1 mr-4 px-3 py-1 rounded-lg bg-slate-800">
            <Button
              variant="ghost"
              size="icon"
              className="h-8 w-8 text-slate-300 hover:text-white"
              onClick={() => navigateToken("prev")}
            >
              <ChevronLeft className="h-4 w-4" />
            </Button>
            <span className="text-sm text-slate-400 min-w-[80px] text-center">
              {highlightedIndex !== null
                ? `${tokenIndices.indexOf(highlightedIndex) + 1} / ${tokenIndices.length}`
                : `${tokenIndices.length} tokenow`}
            </span>
            <Button
              variant="ghost"
              size="icon"
              className="h-8 w-8 text-slate-300 hover:text-white"
              onClick={() => navigateToken("next")}
            >
              <ChevronRight className="h-4 w-4" />
            </Button>
          </div>

          {/* Zoom controls */}
          <div className="flex items-center gap-1 px-3 py-1 rounded-lg bg-slate-800">
            <Button
              variant="ghost"
              size="icon"
              className="h-8 w-8 text-slate-300 hover:text-white"
              onClick={() => setFontSize((s) => Math.max(s - 2, 12))}
            >
              <ZoomOut className="h-4 w-4" />
            </Button>
            <span className="text-sm text-slate-400 min-w-[50px] text-center">{fontSize}px</span>
            <Button
              variant="ghost"
              size="icon"
              className="h-8 w-8 text-slate-300 hover:text-white"
              onClick={() => setFontSize((s) => Math.min(s + 2, 32))}
            >
              <ZoomIn className="h-4 w-4" />
            </Button>
          </div>

          <Button
            variant="ghost"
            size="icon"
            className="h-10 w-10 text-slate-300 hover:text-white hover:bg-slate-800"
            onClick={onClose}
          >
            <X className="h-5 w-5" />
          </Button>
        </div>
      </header>

      {/* Main content - 3 panels */}
      <div className="flex-1 flex overflow-hidden">
        {/* Input panel - Plain text, no highlighting */}
        <div className="flex-1 flex flex-col border-r border-slate-800">
          <div className="px-6 py-3 border-b border-slate-800 bg-slate-900/30">
            <h3 className="text-sm font-medium text-slate-300">Tekst oryginalny</h3>
            <p className="text-xs text-slate-500 mt-0.5">Surowe dane wejsciowe</p>
          </div>
          <div
            ref={inputRef}
            onScroll={() => handleScroll("input")}
            className="flex-1 overflow-auto p-6"
            style={{ fontSize: `${fontSize}px` }}
          >
            <div className="max-w-none text-slate-200 leading-relaxed whitespace-pre-wrap font-mono">
              {inputText}
            </div>
          </div>
        </div>

        {/* Output panel - Tags highlighted */}
        <div className="flex-1 flex flex-col border-r border-slate-800">
          <div className="px-6 py-3 border-b border-slate-800 bg-slate-900/30">
            <h3 className="text-sm font-medium text-slate-300">Tekst zanonimizowany</h3>
            <p className="text-xs text-slate-500 mt-0.5">Tokeny zastepujace dane</p>
          </div>
          <div
            ref={outputRef}
            onScroll={() => handleScroll("output")}
            className="flex-1 overflow-auto p-6"
            style={{ fontSize: `${fontSize}px` }}
          >
            <div className="max-w-none text-slate-200 leading-relaxed whitespace-pre-wrap font-mono">
              {outputSegments.map((segment, i) => {
                if (segment.type === "token") {
                  const tokenInfo = TOKEN_CATEGORIES[segment.content]
                  const isHighlighted = highlightedIndex === segment.index

                  return (
                    <span
                      key={i}
                      data-token-index={segment.index}
                      onClick={() => setHighlightedIndex(segment.index)}
                      className={`
                        cursor-pointer px-1.5 py-0.5 rounded border transition-all duration-300
                        ${tokenInfo?.color || "bg-yellow-500/20 text-yellow-300 border-yellow-500"}
                        ${isHighlighted ? "ring-2 ring-white ring-offset-2 ring-offset-slate-900 scale-105" : "hover:opacity-80"}
                      `}
                    >
                      {segment.content}
                    </span>
                  )
                }
                return <span key={i}>{segment.content}</span>
              })}
            </div>
          </div>
        </div>

        {/* Generated panel - Plain text */}
        {generatedText && (
        <div className="flex-1 flex flex-col bg-green-950/10">
          <div className="px-6 py-3 border-b border-slate-800 bg-green-900/20">
            <h3 className="text-sm font-medium text-green-300">Dane syntetyczne</h3>
            <p className="text-xs text-green-500/70 mt-0.5">Wygenerowany tekst</p>
          </div>
          <div
            ref={generatedRef}
            onScroll={() => handleScroll("generated")}
            className="flex-1 overflow-auto p-6"
            style={{ fontSize: `${fontSize}px` }}
          >
            <div className="max-w-none text-slate-200 leading-relaxed whitespace-pre-wrap font-mono">
              {generatedText}
            </div>
          </div>
        </div>
        )}
      </div>

      {/* Footer with keyboard shortcuts */}
      <footer className="px-6 py-3 border-t border-slate-800 bg-slate-900/50">
        <div className="flex items-center justify-center gap-6 text-xs text-slate-500">
          <span>
            <kbd className="px-1.5 py-0.5 rounded bg-slate-800 text-slate-300 mr-1">Esc</kbd>
            Zamknij
          </span>
          <span>
            <kbd className="px-1.5 py-0.5 rounded bg-slate-800 text-slate-300 mr-1">←</kbd>
            <kbd className="px-1.5 py-0.5 rounded bg-slate-800 text-slate-300 mr-1">→</kbd>
            Nawiguj tokeny
          </span>
          <span>
            <kbd className="px-1.5 py-0.5 rounded bg-slate-800 text-slate-300 mr-1">+</kbd>
            <kbd className="px-1.5 py-0.5 rounded bg-slate-800 text-slate-300 mr-1">-</kbd>
            Zmien rozmiar
          </span>
          <span>Kliknij token aby go podswietlic</span>
        </div>
      </footer>
    </div>
  )
}
