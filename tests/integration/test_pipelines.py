import pytest
from src.anonymizer import Anonymizer
from src.generator import Generator

# These tests run against the REAL API. 
# Marked as integration to separate from fast unit tests.

@pytest.mark.integration
class TestIntegration:
    def test_anonymization_pipeline(self):
        anonymizer = Anonymizer()
        text = "Nazywam się Jan Kowalski z Warszawy."
        result = anonymizer.anonymize(text)
        print(f"Anonymization Result: {result}")
        # We expect at least some tags
        assert "[" in result and "]" in result, "Output should contain tags like [name] or [city]"

    def test_generation_pipeline(self):
        generator = Generator()
        text = "Mieszkam w [city] przy ul. [address]."
        result = generator.generate(text)
        print(f"Generation Result: {result}")
        # We expect tags to be removed/replaced
        assert "[city]" not in result
        assert "[address]" not in result
        assert len(result) > 10

