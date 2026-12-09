from __future__ import annotations

import json
import logging
import re
from typing import Any

import httpx

from app.config import settings

logger = logging.getLogger(__name__)


class OllamaService:
    """Thin async/sync wrapper around local Ollama REST API with deterministic offline fallback."""

    def __init__(self) -> None:
        self.base_url = settings.ollama_base_url.rstrip("/")
        self.model = settings.ollama_model

    def is_available(self, timeout: float = 1.5) -> bool:
        try:
            with httpx.Client(timeout=timeout) as client:
                r = client.get(f"{self.base_url}/api/tags")
                return r.status_code == 200
        except Exception:
            return False

    def generate(
        self,
        prompt: str,
        system: str | None = None,
        timeout: float = 12.0,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": 0.1},
        }
        if system:
            payload["system"] = system

        try:
            with httpx.Client(timeout=timeout) as client:
                resp = client.post(f"{self.base_url}/api/generate", json=payload)
                resp.raise_for_status()
                data = resp.json()
                return {
                    "ok": True,
                    "model": self.model,
                    "response": (data.get("response") or "").strip(),
                    "fallback_used": False,
                }
        except Exception as exc:
            logger.info("Ollama unavailable or timed out (%s); using deterministic fallback.", exc)
            return {
                "ok": False,
                "model": "deterministic-fallback",
                "response": "",
                "fallback_used": True,
                "error": str(exc),
            }

    def extract_structured_claim_json(self, ocr_text: str, language: str = "en") -> dict[str, Any]:
        """Ask local Ollama to refine regex-extracted FRA Form A/B/C fields into strict JSON."""
        if not ocr_text.strip():
            return {"fallback_used": True, "fields": {}}

        system = (
            "You are a factual data extraction assistant for Forest Rights Act (FRA 2006) claim forms in India. "
            "Extract ONLY information explicitly present in the OCR text. Never invent or guess missing values. "
            "Return strictly valid JSON with keys: claim_type (IFR|CR|CFR|null), applicant_name, spouse_name, "
            "father_or_mother_name, claimant_category (FDST|OTFD|PVTG|Community|null), tribe_or_community, "
            "state_name, district_name, block_name, gram_panchayat_name, village_name, "
            "land_area_claimed_ha (number|null), area_habitation_ha (number|null), area_cultivation_ha (number|null), "
            "survey_number, compartment_number, occupied_before_cutoff (boolean|null)."
        )
        prompt = f"Language hint: {language}\nOCR Text:\n{ocr_text[:3500]}\n\nReturn JSON only:"
        res = self.generate(prompt, system=system, timeout=10.0)
        if not res["ok"]:
            return {"fallback_used": True, "fields": {}}

        raw = res["response"]
        match = re.search(r"\{[\s\S]*\}", raw)
        if not match:
            return {"fallback_used": True, "fields": {}}
        try:
            parsed = json.loads(match.group(0))
            if isinstance(parsed, dict):
                return {"fallback_used": False, "model": res["model"], "fields": parsed}
        except json.JSONDecodeError:
            pass
        return {"fallback_used": True, "fields": {}}

    def translate_text(self, text: str, source_lang: str, target_lang: str = "en") -> dict[str, Any]:
        if not text.strip() or source_lang == target_lang:
            return {"translated_text": text, "fallback_used": False, "model": "identity"}

        system = (
            "You are an accurate administrative translator for Indian Forest Rights Act documents. "
            "Translate faithfully without adding commentary or fabricating names/numbers."
        )
        prompt = (
            f"Translate the following text from '{source_lang}' to '{target_lang}'. "
            f"Preserve all proper nouns, survey numbers, and dates verbatim:\n\n{text[:3000]}"
        )
        res = self.generate(prompt, system=system, timeout=10.0)
        if res["ok"] and res["response"]:
            return {"translated_text": res["response"], "fallback_used": False, "model": res["model"]}
        return {
            "translated_text": text,
            "fallback_used": True,
            "model": "deterministic-fallback",
            "note": "Local translation model unavailable; original OCR script preserved.",
        }

    def explain_insight(self, context_summary: str, question: str | None = None) -> dict[str, Any]:
        """Generate natural-language officer guidance grounded strictly in provided verified figures."""
        system = (
            "You are an FRA 2006 Decision Support AI Assistant helping government officers in India. "
            "Strictly use ONLY the verified database metrics given in the context. Never invent statistics, "
            "names, or villages. Remind that legal decisions require human officer/Gram Sabha verification "
            "and missing documents never constitute automatic grounds for rejection (Rule 12A/13)."
        )
        q = question or "Provide a concise 3-bullet operational insight and recommended next administrative actions."
        prompt = f"VERIFIED DATABASE CONTEXT:\n{context_summary}\n\nOFFICER QUESTION:\n{q}"
        res = self.generate(prompt, system=system, timeout=10.0)
        return res


ollama_service = OllamaService()
