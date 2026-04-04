from __future__ import annotations

from app.llm.classifier import classify_question
from app.llm.ollama_client import generate_with_ollama, get_ollama_model, get_qa_mode, ollama_is_enabled
from app.llm.prompt_builder import build_context
from app.llm.retrieval import retrieve_for_question
from app.llm.templates import build_template_answer, unsupported_response


def answer_question(question: str) -> dict:
    classification = classify_question(question)
    if classification["question_type"] == "unsupported":
        return unsupported_response()

    retrieval_result = retrieve_for_question(classification)
    question_type = retrieval_result["question_type"]
    evidence = retrieval_result["evidence"]
    data_sources = retrieval_result["data_sources_used"]
    prompt = build_context(question, retrieval_result)

    if not evidence:
        return build_template_answer(question_type, evidence, data_sources)

    if ollama_is_enabled():
        try:
            generated = generate_with_ollama(prompt)
            if generated:
                return {
                    "answer_text": generated,
                    "question_type": question_type,
                    "answer_mode": "ollama",
                    "data_sources_used": data_sources,
                    "confidence_note": (
                        f"Grounded retrieval with local Ollama generation using {get_ollama_model()} "
                        f"({get_qa_mode()} mode)."
                    ),
                }
        except Exception:
            if get_qa_mode() == "ollama":
                raise

    template_response = build_template_answer(question_type, evidence, data_sources)
    if get_qa_mode() == "auto":
        template_response["confidence_note"] += " Fell back to deterministic template output."
    return template_response
