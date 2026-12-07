from typing import Any, Dict, List


class HalalRuleEngine:
    def evaluate(
        self,
        analyzed_ingredients: List[Dict[str, Any]],
        halal_logo_detected: bool = False,
        halal_logo_confidence: float = 0.0,
    ) -> Dict[str, Any]:
        total = len(analyzed_ingredients)
        haram_items = [i for i in analyzed_ingredients if i["status"] == "Haram"]
        mushbooh_items = [i for i in analyzed_ingredients if i["status"] == "Mushbooh"]
        halal_items = [i for i in analyzed_ingredients if i["status"] == "Halal"]
        unknown_items = [i for i in analyzed_ingredients if i["status"] == "Unknown"]

        counts = {
            "total": total,
            "halal": len(halal_items),
            "mushbooh": len(mushbooh_items),
            "haram": len(haram_items),
            "unknown": len(unknown_items),
        }

        triggered_rules: List[Dict[str, str]] = []

        if haram_items:
            names = ", ".join(i["matched_ingredient"] for i in haram_items)
            triggered_rules.append(
                {
                    "rule_id": "RULE_01_HARAM_VETO",
                    "title": "Prohibited Haram Ingredient Detected",
                    "description": f"Detected Haram substance(s): {names}. Under Islamic dietary jurisprudence, any confirmed Haram constituent renders the product Haram regardless of packaging claims.",
                }
            )
            max_conf = max(i["confidence"] for i in haram_items)
            return {
                "verdict": "Haram",
                "confidence": round(max_conf, 4),
                "risk_score": round(min(0.99, 0.85 + 0.04 * len(haram_items)), 4),
                "counts": counts,
                "triggered_rules": triggered_rules,
            }

        if total == 0:
            triggered_rules.append(
                {
                    "rule_id": "RULE_02_UNREADABLE_TEXT",
                    "title": "No Readable Ingredients Extracted",
                    "description": "OCR could not extract a valid ingredient list. Classified as Mushbooh (Doubtful) until a clear label is scanned.",
                }
            )
            return {
                "verdict": "Mushbooh",
                "confidence": 0.65,
                "risk_score": 0.50,
                "counts": counts,
                "triggered_rules": triggered_rules,
            }

        if mushbooh_items:
            names = ", ".join(i["matched_ingredient"] for i in mushbooh_items)
            if halal_logo_detected and halal_logo_confidence >= 0.75:
                triggered_rules.append(
                    {
                        "rule_id": "RULE_03A_MUSHBOOH_CERTIFIED_OVERRIDE",
                        "title": "Source-Dependent Ingredients Verified via Halal Seal",
                        "description": f"Source-dependent ingredient(s) ({names}) are present, corroborated by a high-confidence Halal certification emblem ({halal_logo_confidence:.0%}).",
                    }
                )
                return {
                    "verdict": "Halal",
                    "confidence": round(min(0.92, halal_logo_confidence), 4),
                    "risk_score": 0.22,
                    "counts": counts,
                    "triggered_rules": triggered_rules,
                }

            triggered_rules.append(
                {
                    "rule_id": "RULE_03B_MUSHBOOH_ESCALATION",
                    "title": "Doubtful / Source-Dependent Ingredients Present",
                    "description": f"Detected Mushbooh ingredient(s): {names}. Origin (plant vs. animal/alcohol) requires manufacturer certification.",
                }
            )
            return {
                "verdict": "Mushbooh",
                "confidence": 0.90,
                "risk_score": round(min(0.75, 0.48 + 0.07 * len(mushbooh_items)), 4),
                "counts": counts,
                "triggered_rules": triggered_rules,
            }

        unknown_ratio = len(unknown_items) / total
        if unknown_ratio > 0.45:
            triggered_rules.append(
                {
                    "rule_id": "RULE_04_UNKNOWN_RATIO_GUARD",
                    "title": "High Proportion of Uncataloged Ingredients",
                    "description": f"{len(unknown_items)} of {total} ingredients ({unknown_ratio:.0%}) are outside the verified Knowledge Base.",
                }
            )
            return {
                "verdict": "Mushbooh",
                "confidence": 0.76,
                "risk_score": 0.45,
                "counts": counts,
                "triggered_rules": triggered_rules,
            }

        triggered_rules.append(
            {
                "rule_id": "RULE_05_VERIFIED_HALAL",
                "title": "All Constituents Verified Permissible",
                "description": f"All {len(halal_items)} recognized ingredients are verified Halal with zero Haram or Mushbooh flags.",
            }
        )
        avg_conf = sum(i["confidence"] for i in halal_items) / max(1, len(halal_items))
        if halal_logo_detected:
            avg_conf = min(0.99, avg_conf + 0.02)
        return {
            "verdict": "Halal",
            "confidence": round(avg_conf, 4),
            "risk_score": 0.06,
            "counts": counts,
            "triggered_rules": triggered_rules,
        }
