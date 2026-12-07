import re
from typing import Any, Dict, List
import pandas as pd
from rapidfuzz import fuzz, process
from config.settings import settings
from knowledge_base.build_knowledge_base import build_knowledge_base


class IngredientAnalyzer:
    def __init__(self) -> None:
        self.kb_path = settings.PROCESSED_DIR / "knowledge_base.csv"
        if not self.kb_path.exists():
            build_knowledge_base()
        self.reload()

    def reload(self) -> None:
        df = pd.read_csv(self.kb_path)
        self.kb_map: Dict[str, Dict[str, Any]] = {}
        for _, row in df.iterrows():
            key = str(row["ingredient"]).strip().lower()
            self.kb_map[key] = {
                "ingredient": key,
                "status": str(row["status"]).strip(),
                "evidence": str(row["evidence"]).strip(),
                "reference": str(row["reference"]).strip(),
                "source": str(row["source"]).strip(),
                "confidence": float(row["confidence"]),
            }
        self.kb_keys = list(self.kb_map.keys())

    @staticmethod
    def normalize_ecode(text: str) -> str:
        return re.sub(r"\be[\s\-]?(\d{3,4}[a-z]?)\b", r"e\1", text.lower())

    def tokenize_ingredients(self, raw_text: str) -> List[str]:
        if not raw_text:
            return []
        cleaned = self.normalize_ecode(raw_text)
        cleaned = re.sub(r"^.*?ingredients?\s*[:\-]\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\(([^)]+)\)", r", \1", cleaned)
        raw_parts = re.split(r"[,;•\n]+", cleaned)

        tokens: List[str] = []
        seen = set()
        for part in raw_parts:
            tok = re.sub(r"^[\d\.\s%\-:]+|[\.\s%\)]+$", "", part).strip()
            if len(tok) >= 2 and tok not in seen:
                seen.add(tok)
                tokens.append(tok)
        return tokens

    def match_token(self, token: str) -> Dict[str, Any]:
        if token in self.kb_map:
            entry = self.kb_map[token]
            return {
                "raw_token": token,
                "matched_ingredient": entry["ingredient"],
                "status": entry["status"],
                "evidence": entry["evidence"],
                "reference": entry["reference"],
                "source": entry["source"],
                "confidence": entry["confidence"],
                "match_score": 100.0,
                "match_type": "exact",
            }

        for status_priority in ("Haram", "Mushbooh", "Halal"):
            for key, entry in self.kb_map.items():
                if entry["status"] != status_priority:
                    continue
                if re.search(rf"\b{re.escape(key)}\b", token):
                    return {
                        "raw_token": token,
                        "matched_ingredient": key,
                        "status": entry["status"],
                        "evidence": entry["evidence"],
                        "reference": entry["reference"],
                        "source": entry["source"],
                        "confidence": round(entry["confidence"] * 0.96, 4),
                        "match_score": 95.0,
                        "match_type": "substring",
                    }

        best = process.extractOne(token, self.kb_keys, scorer=fuzz.token_sort_ratio)
        if best and best[1] >= settings.FUZZY_MATCH_THRESHOLD:
            entry = self.kb_map[best[0]]
            return {
                "raw_token": token,
                "matched_ingredient": entry["ingredient"],
                "status": entry["status"],
                "evidence": entry["evidence"],
                "reference": entry["reference"],
                "source": entry["source"],
                "confidence": round(entry["confidence"] * (best[1] / 100.0), 4),
                "match_score": round(float(best[1]), 2),
                "match_type": "fuzzy",
            }

        return {
            "raw_token": token,
            "matched_ingredient": token,
            "status": "Unknown",
            "evidence": "Ingredient not yet cataloged in the verified Halal Knowledge Base.",
            "reference": "Requires manufacturer source declaration",
            "source": "Knowledge Base Gap",
            "confidence": 0.50,
            "match_score": 0.0,
            "match_type": "unmatched",
        }

    def analyze(self, ingredients_text: str) -> List[Dict[str, Any]]:
        tokens = self.tokenize_ingredients(ingredients_text)
        return [self.match_token(t) for t in tokens]
