from typing import Any, Dict, Optional
import cv2
import httpx
import numpy as np
import pandas as pd
from loguru import logger
from ai_models.explainable_ai import HalalSHAPExplainer
from ai_models.ingredient_analyzer import IngredientAnalyzer
from ai_models.ocr_engine import HalalOCREngine
from ai_models.rule_engine import HalalRuleEngine
from ai_models.yolo_detector import YOLO11ProductDetector
from config.settings import settings


class HalalVerificationPipeline:
    def __init__(self) -> None:
        self.detector = YOLO11ProductDetector()
        self.ocr = HalalOCREngine()
        self.analyzer = IngredientAnalyzer()
        self.rule_engine = HalalRuleEngine()
        self.explainer = HalalSHAPExplainer()
        self._products_cache: Optional[pd.DataFrame] = None

    def _lookup_dataset_barcode(self, barcode: str) -> Optional[Dict[str, str]]:
        products_csv = settings.PROCESSED_DIR / "products.csv"
        if products_csv.exists():
            if self._products_cache is None:
                self._products_cache = pd.read_csv(products_csv, dtype={"barcode": str})
            match = self._products_cache[self._products_cache["barcode"] == barcode]
            if not match.empty:
                row = match.iloc[0]
                return {
                    "product_name": str(row.get("product_name", "Cataloged Product")),
                    "brand": str(row.get("brand", "Unknown Brand")),
                    "ingredients": str(row.get("ingredients", "")),
                }
        return None

    def _lookup_openfoodfacts_live(self, barcode: str) -> Optional[Dict[str, str]]:
        url = f"https://world.openfoodfacts.org/api/v2/product/{barcode}.json"
        try:
            with httpx.Client(timeout=10.0) as client:
                res = client.get(url)
                if res.status_code == 200:
                    data = res.json()
                    if data.get("status") == 1 and data.get("product"):
                        p = data["product"]
                        return {
                            "product_name": p.get("product_name") or f"Product #{barcode}",
                            "brand": p.get("brands") or "Unknown Brand",
                            "ingredients": p.get("ingredients_text") or "",
                        }
        except Exception as exc:
            logger.warning(f"Live OpenFoodFacts lookup failed for {barcode}: {exc}")
        return None

    def verify_ingredients(
        self,
        ingredients_text: str,
        product_name: str = "Scanned Product",
        brand: str = "Unknown Brand",
        barcode: str = "",
        halal_logo_detected: bool = False,
        halal_logo_confidence: float = 0.0,
        ocr_confidence: float = 1.0,
        image_bgr: Optional[np.ndarray] = None,
        detections: Optional[list] = None,
    ) -> Dict[str, Any]:
        analyzed = self.analyzer.analyze(ingredients_text)
        rule_out = self.rule_engine.evaluate(
            analyzed,
            halal_logo_detected=halal_logo_detected,
            halal_logo_confidence=halal_logo_confidence,
        )
        explanation = self.explainer.explain(
            rule_result=rule_out,
            analyzed_ingredients=analyzed,
            halal_logo_confidence=halal_logo_confidence,
            ocr_confidence=ocr_confidence,
            image_bgr=image_bgr,
            detections=detections,
        )
        return {
            "barcode": barcode,
            "product_name": product_name,
            "brand": brand,
            "verdict": rule_out["verdict"],
            "confidence": rule_out["confidence"],
            "risk_score": rule_out["risk_score"],
            "ingredients_text": ingredients_text,
            "halal_logo_detected": halal_logo_detected,
            "halal_logo_confidence": round(halal_logo_confidence, 4),
            "ocr_confidence": round(ocr_confidence, 4),
            "counts": rule_out["counts"],
            "ingredients": analyzed,
            "triggered_rules": rule_out["triggered_rules"],
            "explanation": explanation,
            "detections": detections or [],
        }

    def verify_barcode(self, barcode: str) -> Dict[str, Any]:
        clean_bc = "".join(ch for ch in barcode if ch.isdigit())
        record = self._lookup_dataset_barcode(clean_bc) or self._lookup_openfoodfacts_live(clean_bc)
        if not record:
            return self.verify_ingredients(
                ingredients_text="",
                product_name=f"Unregistered Barcode ({clean_bc})",
                brand="Unknown Brand",
                barcode=clean_bc,
                ocr_confidence=0.0,
            )
        return self.verify_ingredients(
            ingredients_text=record["ingredients"],
            product_name=record["product_name"],
            brand=record["brand"],
            barcode=clean_bc,
            ocr_confidence=1.0,
        )

    def verify_image_bytes(self, image_bytes: bytes) -> Dict[str, Any]:
        arr = np.frombuffer(image_bytes, dtype=np.uint8)
        image_bgr = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if image_bgr is None:
            raise ValueError("Uploaded file is not a valid image.")

        detections = self.detector.detect(image_bgr)
        logo_dets = [d for d in detections if d["class_name"] == "Halal Logo"]
        halal_logo_detected = len(logo_dets) > 0
        halal_logo_conf = max((d["confidence"] for d in logo_dets), default=0.0)

        ocr_out = self.ocr.analyze_image(image_bgr, detections)
        barcode = ocr_out["barcode"]

        if ocr_out["halal_keyword_in_text"] and not halal_logo_detected:
            halal_logo_detected = True
            halal_logo_conf = 0.78

        product_name = "Scanned Packaged Product"
        brand = "Detected via Vision & OCR"
        ingredients_text = ocr_out["ingredients_text"]

        if barcode:
            catalog_rec = self._lookup_dataset_barcode(barcode) or self._lookup_openfoodfacts_live(
                barcode
            )
            if catalog_rec:
                product_name = catalog_rec["product_name"]
                brand = catalog_rec["brand"]
                if len(catalog_rec["ingredients"]) > len(ingredients_text):
                    ingredients_text = catalog_rec["ingredients"]

        return self.verify_ingredients(
            ingredients_text=ingredients_text,
            product_name=product_name,
            brand=brand,
            barcode=barcode,
            halal_logo_detected=halal_logo_detected,
            halal_logo_confidence=halal_logo_conf,
            ocr_confidence=ocr_out["ocr_confidence"],
            image_bgr=image_bgr,
            detections=detections,
        )
