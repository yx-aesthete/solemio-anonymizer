import re
from src.utils.pllum_client import PLLuMClient
from src.generator.prompts import get_generation_prompt
from langchain_core.output_parsers import StrOutputParser

class Generator:
    def __init__(self, **client_kwargs):
        # Default settings if not provided
        if 'temperature' not in client_kwargs:
            client_kwargs['temperature'] = 0.7
        if 'max_tokens' not in client_kwargs:
            # Lower max_tokens to avoid context window overflow (4096 limit)
            # Input can be up to ~2500 tokens, so we leave ~1000 for output.
            client_kwargs['max_tokens'] = 1000
            
        self.client = PLLuMClient(**client_kwargs)
        self.llm = self.client.get_llm()
        self.prompt = get_generation_prompt()
        self.chain = self.prompt | self.llm | StrOutputParser()

    def _extract_result(self, text: str) -> str:
        """
        Extracts text between <RESULT>...</RESULT> tags and cleans output.
        """
        if not text:
            return ""
            
        # Try to find <RESULT> tags (case insensitive, handle typos like RESULTS)
        match = re.search(r"<RESULTS?>(.*?)</RESULTS?>", text, re.DOTALL | re.IGNORECASE)
        if match:
            extracted = match.group(1).strip()
        else:
            # Fallback: use whole text
            extracted = text
        
        # Aggressive cleaning
        cleaned = self._clean_output(extracted)
        
        # Remove any remaining <RESULT> tags that might have leaked
        cleaned = re.sub(r'</?RESULTS?>', '', cleaned, flags=re.IGNORECASE)
        
        # Remove <AVOID> tags that might have leaked in output
        cleaned = re.sub(r'<AVOID>.*?</AVOID>', '', cleaned)
        
        return cleaned.strip()

    def _clean_output(self, text: str) -> str:
        if not text:
            return ""
        cleaned = text
        cleaned = re.sub(r"^```(text|markdown)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
        
        # Remove common conversational fillers
        prefixes = [r"^Oto (zmyślone|przetworzone|wygenerowane) dane:?\s*", r"^Oto wynik:?\s*"]
        for p in prefixes:
            cleaned = re.sub(p, "", cleaned, flags=re.IGNORECASE)
            
        # Remove suffix metadata lists often added by models
        cleaned = re.split(r"\n(#{1,3}|-)\s*(Dane użyte|Użyte dane|Wyjaśnienie)", cleaned, flags=re.IGNORECASE)[0]
        
        return cleaned.strip()

    def _preprocess_input(self, text: str) -> str:
        """
        Normalizes input text tags before sending to LLM.
        Converts {tag} to [tag] to match prompt expectations.
        """
        if not text:
            return ""
            
        # Replace {tag} with [tag]
        return re.sub(r'\{([a-zA-Z0-9_-]+)\}', r'[\1]', text)

    def _add_avoid_hints(self, original_text: str, anonymized_text: str) -> str:
        """
        Adds <AVOID> hints by comparing original and anonymized text contextually.
        Matches tags with original values by looking at surrounding context.
        """
        if not original_text or not anonymized_text:
            return anonymized_text
        
        result = []
        last_pos = 0
        
        # Normalize brackets in anonymized text for processing
        # This assumes anonymized_text has [tag] format
        
        for tag_match in re.finditer(r'\[([a-z-]+)\]', anonymized_text):
            tag_start = tag_match.start()
            tag_end = tag_match.end()
            tag_name = tag_match.group(1)
            
            # Get context BEFORE the tag (up to 20 chars)
            # We use this to find the position in original text
            context_start = max(0, tag_start - 20)
            context_before = anonymized_text[context_start:tag_start]
            
            # Add everything from last position up to the tag
            result.append(anonymized_text[last_pos:tag_end])
            
            # Find this context in original text
            # Note: original text might have slightly different whitespace or punctuation if not perfectly preserved
            # But here we assume anonymizer preserves context well.
            orig_match_pos = original_text.find(context_before)
            
            if orig_match_pos != -1:
                # The tag corresponds to what follows this context in original text
                value_start = orig_match_pos + len(context_before)
                remainder = original_text[value_start:]
                
                original_value = ""
                
                # Extract value based on tag type
                if tag_name in ['name', 'surname']:
                    match = re.match(r'\s*([A-ZĆŁŚŹŻ][a-ząćęłńóśźż]+)', remainder)
                    if match: original_value = match.group(1)
                
                elif tag_name == 'city':
                    match = re.match(r'\s*([A-ZĆŁŚŹŻ][a-ząćęłńóśźż-]+)', remainder)
                    if match: original_value = match.group(1)
                    
                elif tag_name == 'age':
                    match = re.match(r'\s*(\d{1,3})', remainder)
                    if match: original_value = match.group(1)
                
                if original_value and len(original_value) > 1:
                    result.append(f" <AVOID>{original_value}</AVOID>")
            
            last_pos = tag_end
            
        # Add remaining text
        result.append(anonymized_text[last_pos:])
        
        return "".join(result)

    def generate(self, text: str, original_text: str = None) -> str:
        """
        Generates synthetic data. Can optionally use original_text to add AVOID hints.
        """
        if not text or not text.strip():
            return text
            
        try:
            normalized_text = self._preprocess_input(text)
            
            if original_text:
                normalized_text = self._add_avoid_hints(original_text, normalized_text)
            
            # Check estimated token length before sending (rough heuristic: 1 word ~= 1.3 tokens)
            # If input is too long (> 2000 chars ~ 1500 tokens), skip LLM and go straight to fallback
            # to save time and avoid 400 errors.
            if len(normalized_text) > 2500:
                print(f"Input too long ({len(normalized_text)} chars), using fallback...")
                return self._apply_fallback(text)

            print(f"Sending to LLM: {normalized_text[:100]}...") # Log first 100 chars
            response = self.chain.invoke({"input_text": normalized_text})
            result = self._extract_result(response)
            
            # 2. Validation and Retry
            if '[' in result and ']' in result:
                print("Detected tags in output! Retrying generation...")
                response = self.chain.invoke({"input_text": normalized_text + "\n\nUPEWNIJ SIĘ ŻE NIE MA ŻADNYCH TAGÓW []!"})
                result = self._extract_result(response)
                
            # 3. Fallback if still failed
            if '[' in result and ']' in result:
                print("Generation failed tag check twice. Applying fallback replacements.")
                result = self._apply_fallback(result)
                
            print("LLM response received.")
            return result
        except Exception as e:
            print(f"Error during generation: {e}")
            # If generation failed due to API error (e.g. context length),
            # try to apply fallback immediately if tags are present, or return input
            # But better: apply fallback to the INPUT text (removing tags) so we at least return clean text
            if "context length" in str(e) or "tokens" in str(e) or "400" in str(e):
                print("Applying fallback due to API error...")
                return self._apply_fallback(text)
            return text

    def _apply_fallback(self, text: str) -> str:
        """
        Deterministic fallback to remove any remaining tags.
        """
        # Use a simple heuristic for gender: if we replaced name with Jan, use masculine forms if possible?
        # But regex replacement is blind to grammar. We just swap tags.
        # Ideally, we should pick gender-neutral or specific values.
        
        text = re.sub(r'\[name\]', 'Jan', text, flags=re.IGNORECASE)
        text = re.sub(r'\[surname\]', 'Kowalski', text, flags=re.IGNORECASE)
        # ... (other replacements) ...
        
        # But wait, "Jan wylała sok" is wrong. "Jan" is male. "wylała" is female.
        # If the prompt context had "wylała", the tag [name] should have been replaced by a female name.
        # The fallback is DUMB. It just puts "Jan".
        # To fix this in fallback, we can check for gender markers in context!
        
        # Simple context checks for gender:
        female_markers = r'\b(zrobiła|poszła|wylała|napisała|była|miała|chciała|kobieta|pani)\b'
        if re.search(female_markers, text, re.IGNORECASE):
             text = re.sub(r'\[name\]', 'Anna', text, flags=re.IGNORECASE)
             text = re.sub(r'\[surname\]', 'Nowak', text, flags=re.IGNORECASE)
             text = re.sub(r'\[sex\]', 'kobieta', text, flags=re.IGNORECASE)
        else:
             text = re.sub(r'\[name\]', 'Jan', text, flags=re.IGNORECASE)
             text = re.sub(r'\[surname\]', 'Kowalski', text, flags=re.IGNORECASE)
             text = re.sub(r'\[sex\]', 'mężczyzna', text, flags=re.IGNORECASE)

        text = re.sub(r'\[city\]', 'Warszawa', text, flags=re.IGNORECASE)
        text = re.sub(r'\[address\]', 'ul. Przykładowa 1', text, flags=re.IGNORECASE)
        text = re.sub(r'\[email\]', 'email@example.com', text, flags=re.IGNORECASE)
        text = re.sub(r'\[phone\]', '123 456 789', text, flags=re.IGNORECASE)
        text = re.sub(r'\[pesel\]', '90010112345', text, flags=re.IGNORECASE)
        text = re.sub(r'\[document-number\]', 'ABC 123456', text, flags=re.IGNORECASE)
        text = re.sub(r'\[age\]', '30', text, flags=re.IGNORECASE)
        text = re.sub(r'\[company\]', 'Firma Sp. z o.o.', text, flags=re.IGNORECASE)
        text = re.sub(r'\[date\]', '01.01.2023', text, flags=re.IGNORECASE)
        # Clean any remaining generic tags (including polish characters)
        text = re.sub(r'\[.*?\]', 'DANE', text)
        return text

    async def generate_async(self, text: str, original_text: str = None) -> str:
        """
        Async version of generation.
        """
        if not text or not text.strip():
            return text
            
        try:
            normalized_text = self._preprocess_input(text)
            
            if original_text:
                normalized_text = self._add_avoid_hints(original_text, normalized_text)
            
            response = await self.chain.ainvoke({"input_text": normalized_text})
            return self._extract_result(response)
        except Exception as e:
            print(f"Error during async generation: {e}")
            return text
