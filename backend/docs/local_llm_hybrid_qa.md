# Local LLM Hybrid QA

This project now supports a hybrid QA design:

1. Classify the user question into a supported safe type.
2. Retrieve evidence from approved marts and forecast tables only.
3. Build a grounded prompt from that evidence.
4. Optionally send the grounded prompt to a local Ollama model.
5. Fall back to deterministic template answers if the local model is unavailable.

## Recommended Free Local Model

Recommended starting point:

- `qwen2.5:7b`

Why:

- strong enough for concise grounded summarization
- runs locally through Ollama
- no external API billing
- good fit for a portfolio-safe retrieval-plus-generation workflow

If you have more hardware, a larger local model can be swapped in later. The retrieval boundary stays the same.

## Environment Variables

Add these to repo root `.env` or `backend/.env`:

```text
GEIS_QA_MODE=auto
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_MODEL=qwen2.5:7b
OLLAMA_TIMEOUT_SECONDS=20
OLLAMA_NUM_PREDICT=220
```

Modes:

- `template`: deterministic rule-based answers only
- `auto`: try Ollama first, then fall back to deterministic answers
- `ollama`: require Ollama and raise if it is unavailable

## Performance Tuning

If answers feel slow:

- lower `OLLAMA_TIMEOUT_SECONDS` so `auto` mode falls back to templates faster
- lower `OLLAMA_NUM_PREDICT` to shorten the generated answer
- switch to a smaller local model such as `qwen2.5:3b`
- keep `GEIS_QA_MODE=auto` for best UX during demos

## Safe Design

The model does not choose what to read from the database.

Safe boundaries:

- classification is restricted to known supported question types
- retrieval is restricted to approved marts and forecast tables
- sensitive questions are refused before retrieval
- generation sees only the retrieved evidence bundle

This keeps the local model in the role of answer writer, not data access controller.
