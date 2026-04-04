from __future__ import annotations

import json


def build_context(question: str, retrieval_result: dict) -> str:
    question_type = retrieval_result["question_type"]
    evidence = retrieval_result["evidence"]
    sources = retrieval_result["data_sources_used"]

    grounding = json.dumps(evidence, default=str, indent=2) if evidence is not None else "null"
    return (
        "You are a cautious macroeconomic analyst assistant.\n"
        "Answer only from the supplied evidence.\n"
        "Do not invent facts, figures, or causal claims not present in the evidence.\n"
        "If the evidence is thin, say so plainly.\n"
        "Write in concise professional English for strategy and technical stakeholders.\n"
        "Mention the source tables in a natural way when helpful.\n\n"
        f"Question Type: {question_type}\n"
        f"User Question: {question}\n"
        f"Grounding Sources: {', '.join(sources) if sources else 'none'}\n"
        f"Evidence:\n{grounding}\n"
    )
