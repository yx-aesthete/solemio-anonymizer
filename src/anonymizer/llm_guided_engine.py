"""
LLM-Guided Anonymization Engine

Strategy:
1. LLM identifies PII candidates with positions and suggested tags
2. System performs mechanical string replacement at exact positions
3. Original text structure is 100% preserved (except replaced fragments)
"""

import re
import json
import sys
from typing import List, Dict, Tuple
from src.utils.pllum_client import PLLuMClient
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate


class PIICandidate:
    """Represents a PII candidate identified by LLM"""
    def __init__(self, start: int, end: int, text: str, tag: str, confidence: float = 1.0):
        self.start = start
        self.end = end
        self.text = text
        self.tag = tag
        self.confidence = confidence

    def __repr__(self):
        return f"PIICandidate({self.text!r}, {self.start}-{self.end}, {self.tag})"


CANDIDATE_DETECTION_PROMPT = """Wykrywasz dane wrażliwe (PII). Zwracasz TYLKO JSON z kandydatami.

TAGI:
name, surname, age, date-of-birth, date, sex, religion, political-view, ethnicity, sexual-orientation, health, relative, city, address, email, phone, pesel, document-number, company, school-name, job-title, bank-account, credit-card-number, username, secret

ZASADY:
- "mama", "tata" BEZ imienia → NIE taguj
- "mój brat Jan" → taguj "mój brat Jan" jako relative
- Miasto samodzielnie → city
- Miasto + ulica + numer → address (cały fragment)
- Liczba + "lat" → age (tylko liczba)

PRZYKŁADY:

Input: "Jan Kowalski, PESEL 90010112345, ul. Długiej 5 w Warszawie."
{{
  "candidates": [
    {{"text": "Jan", "tag": "name"}},
    {{"text": "Kowalski", "tag": "surname"}},
    {{"text": "90010112345", "tag": "pesel"}},
    {{"text": "ul. Długiej 5 w Warszawie", "tag": "address"}}
  ]
}}

Input: "Kontakt: jan@firma.pl, tel. 500-123-456"
{{
  "candidates": [
    {{"text": "jan@firma.pl", "tag": "email"}},
    {{"text": "500-123-456", "tag": "phone"}}
  ]
}}

Input: "Julianna Zapadk4, 17 lat, z Mińsku Mazowieckiego."
{{
  "candidates": [
    {{"text": "Julianna", "tag": "name"}},
    {{"text": "Zapadk4", "tag": "surname"}},
    {{"text": "17", "tag": "age"}},
    {{"text": "Mińsku Mazowieckiego", "tag": "city"}}
  ]
}}

Zwróć JSON bez komentarzy!
"""


class LLMGuidedAnonymizer:
    def __init__(self, **client_kwargs):
        self.client = PLLuMClient(**client_kwargs)
        self.llm = self.client.get_llm()

        self.prompt = ChatPromptTemplate.from_messages([
            ("system", CANDIDATE_DETECTION_PROMPT),
            ("user", "Tekst do analizy:\n\n{text}")
        ])

        self.chain = self.prompt | self.llm | StrOutputParser()

        # Max text size to send to LLM
        self.max_text_size = 1500

    def _extract_json_from_response(self, response: str) -> Dict:
        """Extract JSON from LLM response, handling various formats"""
        if not response or not response.strip():
            return {"candidates": []}

        # Try direct JSON parse
        try:
            data = json.loads(response)
            # Validate structure
            if isinstance(data, dict) and "candidates" in data:
                if isinstance(data["candidates"], list):
                    return data
            return {"candidates": []}
        except json.JSONDecodeError:
            pass

        # Try to find JSON in markdown code block
        json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', response, re.DOTALL)
        if json_match:
            try:
                data = json.loads(json_match.group(1))
                if isinstance(data, dict) and "candidates" in data:
                    if isinstance(data["candidates"], list):
                        return data
            except json.JSONDecodeError:
                pass

        # Try to find any JSON object with candidates
        json_match = re.search(r'\{[^{}]*"candidates"[^{}]*\[.*?\][^{}]*\}', response, re.DOTALL)
        if json_match:
            try:
                data = json.loads(json_match.group(0))
                if isinstance(data, dict) and "candidates" in data:
                    if isinstance(data["candidates"], list):
                        return data
            except json.JSONDecodeError:
                pass

        # Fallback - log warning but don't crash
        sys.stderr.write(f"Could not parse JSON from LLM response: {response[:200]}\n")
        return {"candidates": []}

    def _find_candidate_positions(self, text: str, candidates: List[Dict]) -> List[PIICandidate]:
        """
        Find exact positions of candidates in text.
        Returns list of PIICandidate objects with start/end positions.
        """
        result = []

        for candidate in candidates:
            # Handle both dict and other types
            if not isinstance(candidate, dict):
                sys.stderr.write(f"Skipping invalid candidate (not a dict): {candidate}\n")
                continue

            candidate_text = candidate.get("text", "")
            tag = candidate.get("tag", "")

            # Skip if no text
            if not candidate_text:
                continue

            # Skip if tag is empty or whitespace (LLM correctly identified non-PII)
            if not tag or not tag.strip():
                continue

            # Find all occurrences of this text
            start = 0
            while True:
                pos = text.find(candidate_text, start)
                if pos == -1:
                    break

                result.append(PIICandidate(
                    start=pos,
                    end=pos + len(candidate_text),
                    text=candidate_text,
                    tag=tag.strip()
                ))

                # For now, only use first occurrence to avoid duplicates
                # TODO: Use context to disambiguate multiple occurrences
                break

        return result

    def _resolve_overlaps(self, candidates: List[PIICandidate]) -> List[PIICandidate]:
        """Remove overlapping candidates, keeping the longest/most specific"""
        if not candidates:
            return []

        # Sort by start position, then by length (descending)
        candidates = sorted(candidates, key=lambda c: (c.start, -(c.end - c.start)))

        result = []
        for candidate in candidates:
            # Check if overlaps with last added
            if result and candidate.start < result[-1].end:
                # Keep the longer one
                if (candidate.end - candidate.start) > (result[-1].end - result[-1].start):
                    result[-1] = candidate
            else:
                result.append(candidate)

        return result

    def _apply_replacements(self, text: str, candidates: List[PIICandidate]) -> str:
        """
        Apply mechanical replacements at exact positions.
        Preserves all text except replaced fragments.
        """
        if not candidates:
            return text

        # Sort by position (reverse order to avoid position shifts)
        candidates = sorted(candidates, key=lambda c: c.start, reverse=True)

        result = text
        for candidate in candidates:
            # Replace text[start:end] with [tag]
            before = result[:candidate.start]
            after = result[candidate.end:]
            result = before + f"[{candidate.tag}]" + after

        return result

    def anonymize(self, text: str) -> str:
        """
        Anonymize text using LLM-guided approach.

        1. LLM identifies candidates
        2. Find exact positions in text
        3. Mechanically replace at positions
        """
        if not text or not text.strip():
            return text

        # For very long texts, process in chunks
        if len(text) > self.max_text_size:
            return self._anonymize_chunked(text)

        try:
            # Step 1: Ask LLM to identify candidates
            response = self.chain.invoke({"text": text})

            # Step 2: Parse JSON response
            data = self._extract_json_from_response(response)
            candidates_data = data.get("candidates", [])

            # Step 3: Find exact positions in text
            candidates = self._find_candidate_positions(text, candidates_data)

            # Step 4: Resolve overlaps
            candidates = self._resolve_overlaps(candidates)

            # Step 5: Apply mechanical replacements
            return self._apply_replacements(text, candidates)

        except Exception as e:
            sys.stderr.write(f"Error during LLM-guided anonymization: {e}\n")
            return text

    def _anonymize_chunked(self, text: str) -> str:
        """Process long text in chunks with overlap"""
        chunk_size = 1200
        overlap = 200

        chunks = []
        start = 0

        while start < len(text):
            end = min(start + chunk_size, len(text))

            # Try to break at sentence boundary
            if end < len(text):
                search_start = max(start, end - 200)
                remaining = text[search_start:end]

                for pattern in [r'[.!?]\s+', r'\n\n', r'\n']:
                    matches = list(re.finditer(pattern, remaining))
                    if matches:
                        match = matches[-1]
                        end = search_start + match.end()
                        break

            chunk_text = text[start:end]
            chunks.append((chunk_text, start, end))

            if end < len(text):
                start = end - overlap
            else:
                break

        # Process each chunk
        results = []
        for chunk_text, chunk_start, chunk_end in chunks:
            anonymized_chunk = self.anonymize(chunk_text)
            results.append((anonymized_chunk, chunk_start, chunk_end))

        # Merge results (simple concatenation, handling overlaps)
        if len(results) == 1:
            return results[0][0]

        merged = []
        for i, (result, start, end) in enumerate(results):
            if i == 0:
                merged.append(result)
            else:
                # Skip overlap region (approximation)
                prev_end = results[i-1][2]
                overlap_chars = end - start - (end - prev_end)
                if overlap_chars > 0 and overlap_chars < len(result):
                    merged.append(result[overlap_chars:])
                else:
                    merged.append(result)

        return "".join(merged)

    async def anonymize_async(self, text: str) -> str:
        """Async version (calls sync for now)"""
        # TODO: Implement true async with chain.ainvoke
        return self.anonymize(text)
