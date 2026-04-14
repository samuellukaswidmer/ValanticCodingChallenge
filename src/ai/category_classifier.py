from __future__ import annotations

import json
from dataclasses import dataclass

from src.ai.config import get_openai_api_key, get_openai_model


ALLOWED_CATEGORIES = [
    "holzwerkstoffe",
    "parkett",
    "compactplatten",
    "latten",
    "klebstoffe",
    "pflegeprodukte",
    "kanten",
    "unknown",
]


@dataclass
class CategoryClassificationResult:
    category: str | None
    api_called: bool
    model: str | None
    reason: str


def classify_category(
    *,
    seo_titel: str,
    seo_beschreibung: str,
    lieferant: str,
    masse_lbs_mm: str,
    mengeneinheit: str,
) -> CategoryClassificationResult:
    api_key = get_openai_api_key()
    if not api_key:
        return CategoryClassificationResult(
            category=None,
            api_called=False,
            model=None,
            reason="OPENAI_API_KEY not found in .env, so no OpenAI request was made.",
        )

    try:
        from openai import OpenAI
    except ImportError:
        return CategoryClassificationResult(
            category=None,
            api_called=False,
            model=None,
            reason="OpenAI Python package not installed, so no OpenAI request was made.",
        )

    model = get_openai_model()
    client = OpenAI(api_key=api_key)
    prompt = _build_prompt(
        seo_titel=seo_titel,
        seo_beschreibung=seo_beschreibung,
        lieferant=lieferant,
        masse_lbs_mm=masse_lbs_mm,
        mengeneinheit=mengeneinheit,
    )

    response = client.responses.create(
        model=model,
        input=prompt,
    )

    output_text = getattr(response, "output_text", "").strip()
    if not output_text:
        return CategoryClassificationResult(
            category=None,
            api_called=True,
            model=model,
            reason="OpenAI request was made, but the response contained no output_text.",
        )

    try:
        parsed = json.loads(output_text)
    except json.JSONDecodeError:
        return CategoryClassificationResult(
            category=None,
            api_called=True,
            model=model,
            reason="OpenAI request was made, but the response was not valid JSON.",
        )

    category = parsed.get("warengruppe")
    if category not in ALLOWED_CATEGORIES or category == "unknown":
        return CategoryClassificationResult(
            category=None,
            api_called=True,
            model=model,
            reason="OpenAI request was made, but no allowed ERP category was returned.",
        )
    return CategoryClassificationResult(
        category=category,
        api_called=True,
        model=model,
        reason=f"OpenAI request was made successfully with model '{model}'.",
    )


def _build_prompt(
    *,
    seo_titel: str,
    seo_beschreibung: str,
    lieferant: str,
    masse_lbs_mm: str,
    mengeneinheit: str,
) -> str:
    categories = ", ".join(ALLOWED_CATEGORIES)
    return f"""
You classify products into a fixed ERP product-group taxonomy.

Rules:
- Choose exactly one value from this list: {categories}
- The output category must be one of the allowed ERP categories, not a copied source phrase.
- Do not repeat the original wording from the product text unless it exactly matches an allowed category.
- If the evidence is insufficient or ambiguous, return "unknown".
- Use the product semantics, typical sales unit, and dimension pattern if helpful.
- Return JSON only with this exact shape:
  {{"warengruppe":"<allowed_category>","reason":"short explanation"}}

Product evidence:
- seo_titel: {json.dumps(seo_titel, ensure_ascii=False)}
- seo_beschreibung: {json.dumps(seo_beschreibung, ensure_ascii=False)}
- lieferant: {json.dumps(lieferant, ensure_ascii=False)}
- masse_lbs_mm: {json.dumps(masse_lbs_mm, ensure_ascii=False)}
- mengeneinheit: {json.dumps(mengeneinheit, ensure_ascii=False)}
""".strip()
