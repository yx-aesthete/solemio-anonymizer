import pytest
from unittest.mock import patch, MagicMock
from src.anonymizer.engine import Anonymizer
from src.generator.engine import Generator
from src.utils.pllum_client import PLLuMClient

# Mock PLLuM Client to avoid API calls in unit tests
@pytest.fixture
def mock_llm():
    with patch('src.utils.pllum_client.ChatOpenAI') as mock:
        yield mock

class TestAnonymizer:
    def test_anonymize_basic(self, mock_llm):
        # Mock response
        mock_instance = mock_llm.return_value
        mock_instance.invoke.return_value.content = "Nazywam się [name], mieszkam w [city]."
        
        anonymizer = Anonymizer()
        # Override internal chain to use mock llm directly for simplicity or just trust the mock injection
        # Since Anonymizer inits LLM in __init__, we need to patch PLLuMClient inside the module or mock get_llm
        
        with patch.object(Anonymizer, '__init__', lambda x: None):
            anonymizer = Anonymizer()
            anonymizer.chain = MagicMock()
            anonymizer.chain.invoke.return_value = "Nazywam się [name], mieszkam w [city]."
            
            result = anonymizer.anonymize("Nazywam się Jan, mieszkam w Warszawie.")
            assert "[name]" in result
            assert "[city]" in result

    def test_anonymize_empty(self):
        anonymizer = Anonymizer()
        result = anonymizer.anonymize("")
        assert result == ""

    def test_anonymize_none(self):
        anonymizer = Anonymizer()
        result = anonymizer.anonymize(None)
        assert result is None

class TestGenerator:
    def test_generate_basic(self, mock_llm):
        with patch.object(Generator, '__init__', lambda x: None):
            generator = Generator()
            generator.chain = MagicMock()
            generator.chain.invoke.return_value = "Nazywam się Anna Nowak."
            
            result = generator.generate("Nazywam się [name] [surname].")
            assert "Anna" in result
            assert "[name]" not in result

    def test_generate_empty(self):
        generator = Generator()
        result = generator.generate("")
        assert result == ""

