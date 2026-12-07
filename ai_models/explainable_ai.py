import base64
from typing import Any, Dict, List, Optional
import cv2
import numpy as np
import shap


class HalalSHAPExplainer:
    FEATURE_NAMES = [
        "haram_ingredient_count",
        "mushbooh_ingredient_count",
        "halal_ingredient_ratio",
        "unknown_ingredient_ratio",
        "halal_logo_confidence",
        "ocr_confidence",
    ]

    def __init__(self) -> None:
        self.weights = np.array([0.55, 0.28, -0.25, 0.18, -0.20, -0.05], dtype=np.float64)
        self.intercept = 0.25
        background = np.zeros((1, len(self.FEATURE_NAMES)), dtype=np.float64)
        masker = shap.maskers.Independent(background)
        self.explainer = shap.LinearExplainer((self.weights, self.intercept), masker)

    def _render_annotated_image(
        self, image_bgr: Optional[np.ndarray], detections: List[Dict[str, Any]]
    ) -> Optional[str]:
        if image_bgr is None or image_bgr.size == 0:
            return None
        canvas = image_bgr.copy()
        color_map = {
            "Product": (20, 184, 166),
            "Ingredient Area": (59, 130, 246),
            "Nutrition Table": (245, 158, 11),
            "Halal Logo": (16, 185, 129),
            "Barcode": (168, 85, 247),
        }
        for det in detections:
            x1, y1, x2, y2 = det["bbox"]
            cname = det["class_name"]
            conf = det["confidence"]
            color = color_map.get(cname, (20, 184, 166))
            cv2.rectangle(canvas, (x1, y1), (x2, y2), color, 2)
            label = f"{cname} {conf:.0%}"
            cv2.putText(
                canvas,
                label,
                (x1, max(18, y1 - 6)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                color,
                2,
                cv2.LINE_AA,
            )
        ok, buf = cv2.imencode(".jpg", canvas, [int(cv2.IMWRITE_JPEG_QUALITY), 85])
        if not ok:
            return None
        return base64.b64encode(buf.tobytes()).decode("utf-8")

    def explain(
        self,
        rule_result: Dict[str, Any],
        analyzed_ingredients: List[Dict[str, Any]],
        halal_logo_confidence: float,
        ocr_confidence: float,
        image_bgr: Optional[np.ndarray] = None,
        detections: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        counts = rule_result["counts"]
        total = max(1, counts["total"])

        feature_vec = np.array(
            [
                [
                    float(counts["haram"]),
                    float(counts["mushbooh"]),
                    float(counts["halal"]) / total,
                    float(counts["unknown"]) / total,
                    float(halal_logo_confidence),
                    float(ocr_confidence),
                ]
            ],
            dtype=np.float64,
        )

        raw_shap = self.explainer.shap_values(feature_vec)
        shap_vals = np.asarray(raw_shap, dtype=np.float64).reshape(-1)

        feature_attributions = []
        for idx, fname in enumerate(self.FEATURE_NAMES):
            sv = float(shap_vals[idx])
            feature_attributions.append(
                {
                    "feature": fname,
                    "value": round(float(feature_vec[0, idx]), 4),
                    "shap_value": round(sv, 4),
                    "direction": "increases_risk" if sv > 0 else "supports_halal",
                }
            )

        ingredient_attributions = []
        for item in analyzed_ingredients:
            st = item["status"]
            impact = (
                0.65
                if st == "Haram"
                else (0.32 if st == "Mushbooh" else (0.10 if st == "Unknown" else -0.15))
            )
            ingredient_attributions.append(
                {
                    "ingredient": item["matched_ingredient"],
                    "status": st,
                    "risk_contribution": impact,
                    "reference": item["reference"],
                }
            )

        verdict = rule_result["verdict"]
        conf = rule_result["confidence"]
        rule_desc = (
            rule_result["triggered_rules"][0]["description"]
            if rule_result["triggered_rules"]
            else ""
        )
        summary = f"Final Verdict: {verdict.upper()} (Confidence: {conf:.1%}). {rule_desc}"

        annotated_b64 = self._render_annotated_image(image_bgr, detections or [])

        return {
            "summary": summary,
            "shap_feature_attributions": feature_attributions,
            "ingredient_attributions": ingredient_attributions,
            "annotated_image_base64": annotated_b64,
        }
