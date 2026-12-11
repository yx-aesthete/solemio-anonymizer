import sys
import re
import asyncio
from src.utils.pllum_client import PLLuMClient
from src.anonymizer.prompts import get_anonymization_prompt
from langchain_core.output_parsers import StrOutputParser

class Anonymizer:
    def __init__(self, **client_kwargs):
        self.client = PLLuMClient(**client_kwargs)
        self.llm = self.client.get_llm()
        self.prompt = get_anonymization_prompt()
        self.chain = self.prompt | self.llm | StrOutputParser()

        # Sliding window settings for long texts
        self.max_chunk_size = 1200  # Conservative limit to avoid token overflow
        self.overlap_size = 200      # Overlap to preserve context at boundaries

        # Tag whitelist - strict enforcement
        self.allowed_tags = {
            'name', 'surname', 'city', 'address', 'phone', 'email', 'pesel',
            'age', 'sex', 'date', 'date-of-birth', 'company', 'document-number',
            'job-title', 'relative', 'health', 'bank-account', 'username',
            'political-view', 'religion', 'secret', 'school-name', 'ethnicity',
            'sexual-orientation', 'credit-card-number'
        }

    def _chunk_text_with_overlap(self, text: str) -> list[tuple[str, int, int]]:
        """
        Splits text into overlapping chunks using sliding window.
        Returns list of (chunk_text, start_pos, end_pos) tuples.
        """
        if len(text) <= self.max_chunk_size:
            return [(text, 0, len(text))]

        chunks = []
        start = 0

        while start < len(text):
            end = min(start + self.max_chunk_size, len(text))

            # If not at end, try to break at sentence boundary
            if end < len(text):
                # Look for sentence end within last 200 chars of chunk
                search_start = max(start, end - 200)
                remaining = text[search_start:end]

                # Find last sentence boundary
                match = None
                for pattern in [r'[.!?]\s+', r'\n\n', r'\n']:
                    matches = list(re.finditer(pattern, remaining))
                    if matches:
                        match = matches[-1]
                        break

                if match:
                    # Adjust end to sentence boundary
                    end = search_start + match.end()

            chunk_text = text[start:end]
            chunks.append((chunk_text, start, end))

            # Move start forward, leaving overlap
            if end < len(text):
                start = end - self.overlap_size
            else:
                break

        return chunks

    def _merge_overlapping_results(self, chunks_with_positions: list[tuple[str, int, int]],
                                   results: list[str]) -> str:
        """
        Merges results from overlapping chunks, deduplicating the overlap regions.
        """
        if len(results) == 1:
            return results[0]

        merged = []

        for i, (result, (chunk_text, start, end)) in enumerate(zip(results, chunks_with_positions)):
            if i == 0:
                # First chunk - take everything
                merged.append(result)
            else:
                # For subsequent chunks, skip the overlap region
                # The overlap was at the START of this chunk
                prev_end = chunks_with_positions[i-1][2]
                overlap_chars = end - start - (end - prev_end)

                # Remove first N chars that were already processed
                if overlap_chars > 0 and overlap_chars < len(result):
                    merged.append(result[overlap_chars:])
                else:
                    merged.append(result)

        return "".join(merged)

    def _extract_result(self, text: str) -> str:
        """
        Extracts text between <RESULT>...</RESULT> tags.
        """
        if not text:
            return ""
            
        match = re.search(r"<RESULT>(.*?)</RESULT>", text, re.DOTALL)
        if match:
            return match.group(1).strip()
            
        return self._clean_output(text)

    def _clean_output(self, text: str) -> str:
        """
        Post-processing to remove conversational fillers.
        """
        if not text:
            return ""
            
        cleaned = text
        cleaned = re.sub(r"^```(text|markdown)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)

        prefixes_to_remove = [
            r"^Oto (zanonimizowany|przetworzony|wynikowy|Twoje dane|dane) tekst:?\s*",
            r"^Przesyłam (zanonimizowany|przetworzony) tekst:?\s*",
            r"^Tekst po anonimizacji:?\s*",
            r"^Wynik:?\s*",
            r"^Oto wynik:?\s*",
            r"^Zanonimizowano:?\s*",
            r"^Anonimizacja:?\s*",
            r"^Oto dane:?\s*",
            r"^Oto (zanonimizowane|przetworzone) dane:?\s*",
            r"^Przykro mi, ale.*?\n+",
            r"^Jako model językowy.*?\n+",
            r"^Rozumiem.*?\n+",
            r"^Oczywiście.*?\n+",
            r"^Alternatywnie.*?\n+"
        ]
        
        for pattern in prefixes_to_remove:
            cleaned = re.sub(pattern, "", cleaned, flags=re.IGNORECASE | re.DOTALL)

        suffixes_to_remove = [
            r"\n+Zachowano.*$",
            r"\n+Zastąpiono.*$",
            r"\n+W tekście zastąpiono.*$",
            r"\n+Wyjaśnienie:.*$",
            r"\n+Zmieniono:.*$",
            r"\n+Uwaga:.*$",
            r"\n+Jeśli potrzebujesz.*$",
            r"\n+Czy mogę pomóc.*$"
        ]
        
        for pattern in suffixes_to_remove:
            cleaned = re.sub(pattern, "", cleaned, flags=re.IGNORECASE | re.DOTALL)

        cleaned = cleaned.strip().strip('"').strip("'")
        
        return cleaned

    def _enforce_tag_whitelist(self, text: str) -> str:
        """
        Reverts unknown tags like [pizza] to plain text "pizza".
        """
        def replace_unknown(match):
            tag_content = match.group(1)
            if tag_content in self.allowed_tags:
                return match.group(0) # Keep it
            return tag_content # Revert to content
            
        # Handle [tag]
        text = re.sub(r'\[([a-zA-Z0-9_-]+)\]', replace_unknown, text)
        
        return text

    def _post_process_safety_net(self, text: str) -> str:
        """
        Applies regex-based safety net to catch missed PII.
        """
        if not text:
            return ""
            
        cleaned = text
        
        # Enforce whitelist FIRST to clean up garbage tags
        cleaned = self._enforce_tag_whitelist(cleaned)
        
        # Fix mixed brackets
        tag_pattern = r'\{(' + '|'.join(self.allowed_tags) + r')\}'
        cleaned = re.sub(tag_pattern, lambda m: f"[{m.group(1)}]", cleaned)
        
        # Safety nets
        cleaned = re.sub(r'\b\d{11}\b', '[pesel]', cleaned)
        cleaned = re.sub(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', '[email]', cleaned)
        phone_pattern = r'(?<!\w)(\(?(\+|00)?48\)?)?[ -]?\d{3}[ -]?\d{3}[ -]?\d{3}(?!\w)'
        cleaned = re.sub(phone_pattern, '[phone]', cleaned)
        
        return cleaned

    def anonymize(self, text: str) -> str:
        """
        Anonymizes the input text with sliding window for long texts.
        """
        if not text or not text.strip():
            return text

        chunks_with_pos = self._chunk_text_with_overlap(text)

        if len(chunks_with_pos) == 1:
            chunk_text = chunks_with_pos[0][0]
            try:
                response = self.chain.invoke({"input_text": chunk_text})
                cleaned = self._extract_result(response)
                return self._post_process_safety_net(cleaned)
            except Exception as e:
                sys.stderr.write(f"Error during anonymization: {e}\n")
                return text

        # Process multiple chunks
        try:
            results = []
            for chunk_text, _, _ in chunks_with_pos:
                response = self.chain.invoke({"input_text": chunk_text})
                results.append(self._extract_result(response))

            merged = self._merge_overlapping_results(chunks_with_pos, results)
            return self._post_process_safety_net(merged)

        except Exception as e:
            sys.stderr.write(f"Error during chunked anonymization: {e}\n")
            return text

    async def anonymize_async(self, text: str) -> str:
        """
        Async version with sliding window overlap for long texts.
        """
        if not text or not text.strip():
            return text

        chunks_with_pos = self._chunk_text_with_overlap(text)

        if len(chunks_with_pos) == 1:
            chunk_text = chunks_with_pos[0][0]
            try:
                response = await self.chain.ainvoke({"input_text": chunk_text})
                cleaned = self._extract_result(response)
                return self._post_process_safety_net(cleaned)
            except Exception as e:
                sys.stderr.write(f"Error during async anonymization: {e}\n")
                return text

        # Process multiple chunks with overlap
        try:
            tasks = [self.chain.ainvoke({"input_text": chunk_text})
                    for chunk_text, _, _ in chunks_with_pos]
            responses = await asyncio.gather(*tasks)
            processed_results = [self._extract_result(resp) for resp in responses]

            # Merge overlapping chunks
            merged = self._merge_overlapping_results(chunks_with_pos, processed_results)
            return self._post_process_safety_net(merged)

        except Exception as e:
            sys.stderr.write(f"Error during async chunked anonymization: {e}\n")
            return text
