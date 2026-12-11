# SoleMio Anonymizer

Anonymiser for Polish conversational text: it replaces personal data with category tags and can refill the gaps with synthetic, correctly inflected values, for preparing language-model training data.

Built at HackNation 2025 (6–7 December 2025) for the "Dane bez twarzy" (Data without faces) challenge, set by the consortium behind PLLuM, the Polish large language model. Early working name: AnonimAIzer.

## What it does

- **Anonymisation.** Input `Nazywam się Jan Kowalski, mój PESEL to 90010112345.` becomes `Nazywam się [name] [surname], mój PESEL to [pesel].` Around 25 categories are supported, from names, addresses, PESEL and document numbers to health, religion and political views.
- **Context, not dictionaries.** A city mentioned as a holiday destination is `[city]`; the same city inside a home address is `[address]`.
- **Legal references are protected.** Citations such as "Dz. U." and technical terms are restored if the model tags them by mistake.
- **Synthetic data generation.** Tags are filled with new values that fit the sentence: case endings ("w [city]" becomes "w Radomiu"), gender agreement with the verbs, a consistent identity across a sentence. Hints stop the model from reusing the original values, and the output is regenerated if any tag remains.

## How it works

```mermaid
flowchart LR
  IN[Raw text] --> RX[Regex pre-scan: PESEL with checksum, IDs, e-mails, phones]
  RX --> NER[Fine-tuned HerBERT NER: names, places, companies, addresses]
  NER --> PP[Post-processing: legal references, tag merging]
  PP --> OUT[Text with tags]
  OUT --> GEN[LLM generation via OpenAI-compatible API]
  GEN --> SYN[Synthetic text]
```

1. **Offline anonymisation.** Regex handles structured identifiers; a token-classification model fine-tuned from `allegro/herbert-base-cased` handles context-dependent entities. BIO labels are mapped to the required `[tag]` format. Personal data never leaves the machine at this stage.
2. **Two engines.** `--engine herbert` (regex + NER, local) and `--engine llm` (prompted LLM with a sliding window for long texts).
3. **Generation.** A prompted LLM (PLLuM 12B during the hackathon, through an OpenAI-compatible endpoint via LangChain) fills the tags.
4. **Evaluation tools.** Scripts compare output with a reference line by line and report similarity and tag ratios; a small Next.js app (`ui_eval/`) supports manual side-by-side review.

![HerBERT learning curve](herbert_learning_curve.png)

## Tech stack

Python 3.9+, PyTorch, Hugging Face Transformers (HerBERT), LangChain + OpenAI-compatible client, pandas · Next.js, TypeScript, shadcn/ui for the evaluation UI · pytest.

## Run it locally

```bash
pip install -r requirements.txt
# create .env with PLLUM_API_KEY, PLLUM_BASE_URL and PLLUM_MODEL_NAME (OpenAI-compatible endpoint)
# needed for the llm engine and for generation; the herbert engine runs offline
python main.py demo
```

The `herbert` engine needs model weights in `./herbert_pii_ner/final_v2`. They are not in the repository; train them with `scripts/generate_training_v4.py` and `scripts/finetune_herbert_ner_v2.py`, which expect the challenge dataset (`requirements/orig.txt` and `requirements/anonimised.txt`, not included).

```bash
python main.py anonymize --input "input.txt" --output "output.txt" --engine herbert
python main.py generate  --input "output.txt" --output "synthetic.txt"
python main.py anonymize --input "Jan Kowalski mieszka w Krakowie." --format json
pytest
```

Evaluation UI: `cd ui_eval && npm install && npm run dev` (expects a Python virtualenv in `./venv`).

## Project structure

```
src/anonymizer/   regex, HerBERT, hybrid and LLM engines, prompts
src/generator/    synthetic data generation
src/utils/        LLM client, dataset conversion, text alignment
scripts/          training data generation, fine-tuning, benchmarks, analysis
tests/            unit, integration and edge-case tests
ui_eval/          Next.js app for manual review
submission/       challenge write-ups (preprocessing, synthetic generation, performance)
```

## Status

Hackathon project, not maintained. Prompts, comments and write-ups are partly in Polish.

More of my work: [madejski.ai](https://madejski.ai)
