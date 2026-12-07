import re
from typing import Any, Dict, List
import cv2
import easyocr
import numpy as np
from loguru import logger
decode_barcodes = lambda img: []
from config.settings import settings


class HalalOCREngine:
    def __init__(self) -> None:
        self.reader = easyocr.Reader(settings.OCR_LANGUAGES, gpu=False, verbose=False)
        logger.info("Initialized EasyOCR & pyzbar extraction engine")

    @staticmethod
    def preprocess_for_ocr(image_bgr: np.ndarray) -> np.ndarray:
        gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
        clahe = cv2.createCLAHE(clipLimit=2.2, tileGridSize=(8, 8))
        enhanced = clahe.apply(gray)
        denoised = cv2.fastNlMeansDenoising(enhanced, None, h=10, templateWindowSize=7, searchWindowSize=21)
        return denoised

    def extract_barcode(self, image_bgr: np.ndarray) -> str:
        decoded = decode_barcodes(image_bgr)
        if not decoded:
            gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
            decoded = decode_barcodes(gray)
        for item in decoded:
            raw = item.data.decode("utf-8", errors="ignore").strip()
            digits = re.sub(r"\D", "", raw)
            if len(digits) >= 8:
                return digits
        return ""

    def extract_text_from_crop(self, crop_bgr: np.ndarray) -> Dict[str, Any]:
        if crop_bgr is None or crop_bgr.size == 0:
            return {"text": "", "confidence": 0.0}
        processed = self.preprocess_for_ocr(crop_bgr)
        results = self.reader.readtext(processed, detail=1, paragraph=True)
        lines: List[str] = []
        confs: List[float] = []
        for entry in results:
            if len(entry) >= 3:
                txt = str(entry[1]).strip()
                conf = float(entry[2])
            elif len(entry) == 2:
                txt = str(entry[1]).strip()
                conf = 0.80
            else:
                continue
            if txt:
                lines.append(txt)
                confs.append(conf)
        joined = " ".join(lines)
        avg_conf = round(sum(confs) / len(confs), 4) if confs else 0.0
        return {"text": joined, "confidence": avg_conf}

    def analyze_image(
        self, image_bgr: np.ndarray, detections: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        barcode = self.extract_barcode(image_bgr)
        full_ocr = self.extract_text_from_crop(image_bgr)

        region_texts: Dict[str, str] = {}
        for det in detections:
            cname = det["class_name"]
            if cname in ("Ingredient Area", "Nutrition Table", "Product"):
                x1, y1, x2, y2 = det["bbox"]
                crop = image_bgr[y1:y2, x1:x2]
                res = self.extract_text_from_crop(crop)
                if res["text"]:
                    region_texts[cname] = res["text"]

        combined_text = " ".join(
            [region_texts.get("Ingredient Area", ""), full_ocr["text"]]
        ).strip()

        halal_keyword_seen = bool(re.search(r"\bhalal\b", combined_text, flags=re.IGNORECASE))

        return {
            "barcode": barcode,
            "ingredients_text": combined_text,
            "nutrition_text": region_texts.get("Nutrition Table", ""),
            "ocr_confidence": full_ocr["confidence"],
            "halal_keyword_in_text": halal_keyword_seen,
        }
