# Plan: PLLuM Anonymization & Generation System

## 1. Environment Setup

- **Create `.env.example`**: Define the required environment variables for the PLLuM API.
- **Create `requirements.txt`**: List dependencies including `langchain`, `langchain-openai`, `python-dotenv`, and `pandas` (for data handling).
- **Setup Python Environment**: Initialize the virtual environment and install dependencies.

## 2. Data Ingestion & Analysis

- **Load Data**: Create a utility to read `requirements/orig.txt` (Tags) and `requirements/anonymized.txt` (Synthetic/Raw).
- **Alignment Check**: Analyze if the files are line-by-line parallel or loosely paired to determine the best evaluation strategy.

## 3. PLLuM Client Integration

- **Model Wrapper**: Create a `PLLuMClient` class wrapping `ChatOpenAI` with the specific configuration (base_url, model_name, headers) provided by the user.
- **Configuration**: Ensure the API key is loaded securely from `.env`.

## 4. Implementation: Anonymization & Generation

We will implement two core pipelines based on the dual nature of the requirements and files:

### A. Anonymization Pipeline (Raw -> Tags)

- **Goal**: Detect PII in raw text (like `anonymized.txt`) and replace it with tags (e.g., `[name]`, `[city]`).
- **Method**: Use PLLuM with a few-shot prompt template, demonstrating the mapping from PII to standard tags.

### B. Synthetic Data Generation Pipeline (Tags -> Synthetic)

- **Goal**: Take tagged text (like `orig.txt`) and generate consistent, context-aware synthetic PII.
- **Method**: Use PLLuM to fill slots in the tagged text, ensuring morphological consistency (as requested in requirements).

## 5. Execution & Demo

- **CLI Script**: Create a main script `main.py` to run either pipeline.
- **Example Run**: Demonstrate the system processing a sample sentence using the PLLuM model.