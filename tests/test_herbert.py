import asyncio
import random
from src.anonymizer.hybrid_engine import HybridAnonymizer
from src.anonymizer.herbert_engine import HerbertAnonymizer
# from src.anonymizer.llm_guided_engine import LLMGuidedAnonymizer

async def main():
    # Load random lines
    with open('requirements/orig.txt', 'r', encoding='utf-8') as f:
        lines = [line.strip() for line in f if line.strip() and len(line.strip()) > 50]
    
    random.seed(42)
    test_lines = random.sample(lines, 10)
    
    print("Initializing anonymizers...")
    hybrid = HybridAnonymizer(use_llm_fallback=False)
    herbert = HerbertAnonymizer(use_ner=True)
    
    print("\nRunning tests...")
    
    for i, original in enumerate(test_lines, 1):
        print(f"\nTEST {i}/10")
        print("="*100)
        print(f"📄 ORIGINAL:\n{original[:200]}..." if len(original) > 200 else f"📄 ORIGINAL:\n{original}")
        
        # 1. Hybrid (Regex only)
        result_hybrid = hybrid.anonymize(original)
        print(f"\n⚡ HYBRID (Regex-only):\n{result_hybrid[:200]}..." if len(result_hybrid) > 200 else f"\n⚡ HYBRID (Regex-only):\n{result_hybrid}")
        
        # 2. HerBERT
        try:
            result_herbert = herbert.anonymize(original)
            print(f"\n🦅 HERBERT (Regex + Polish BERT):\n{result_herbert[:200]}..." if len(result_herbert) > 200 else f"\n🦅 HERBERT (Regex + Polish BERT):\n{result_herbert}")
        except Exception as e:
            print(f"\n🦅 HERBERT ERROR: {e}")
            result_herbert = ""

        # Stats
        tags_hybrid = result_hybrid.count('[')
        tags_herbert = result_herbert.count('[')
        
        print(f"\n📊 STATS:")
        print(f"  Hybrid: {tags_hybrid} tags")
        print(f"  HerBERT: {tags_herbert} tags")
        print("="*100)

if __name__ == "__main__":
    asyncio.run(main())

