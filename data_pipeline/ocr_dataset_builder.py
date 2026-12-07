import cv2
import pandas as pd
from loguru import logger
from config.settings import settings


class OCRDatasetBuilder:
    def __init__(self) -> None:
        settings.ensure_directories()

    def run(self, max_images: int = 5000) -> None:
        products_csv = settings.PROCESSED_DIR / "products.csv"
        if not products_csv.exists():
            logger.warning("products.csv not found; skipping OCR dataset build.")
            return

        df = pd.read_csv(products_csv, dtype={"barcode": str}).head(max_images)
        records = []

        for _, row in df.iterrows():
            barcode = str(row["barcode"]).strip()
            img_path = settings.IMAGES_DIR / f"{barcode}.jpg"
            if not img_path.exists():
                continue

            img = cv2.imread(str(img_path))
            if img is None:
                continue

            h, w = img.shape[:2]
            regions = {
                "product_name": (img[0 : int(h * 0.35), :], str(row.get("product_name", ""))),
                "ingredients": (
                    img[int(h * 0.35) : int(h * 0.78), :],
                    str(row.get("ingredients", "")),
                ),
                "nutrition": (
                    img[int(h * 0.50) : int(h * 0.88), :],
                    str(row.get("nutrition", "")),
                ),
                "barcode": (img[int(h * 0.72) : h, :], barcode),
            }

            for region_name, (crop, label_text) in regions.items():
                if crop.size == 0 or not label_text.strip():
                    continue
                crop_rel = f"crops/{region_name}/{barcode}.jpg"
                crop_abs = settings.OCR_DATASET_DIR / crop_rel
                cv2.imwrite(str(crop_abs), crop)
                records.append(
                    {
                        "barcode": barcode,
                        "region": region_name,
                        "crop_path": crop_rel,
                        "ground_truth_text": label_text.strip(),
                    }
                )

        out_csv = settings.OCR_DATASET_DIR / "ocr_labels.csv"
        pd.DataFrame(records).to_csv(out_csv, index=False, encoding="utf-8")
        logger.info(f"Generated {len(records)} OCR region crops indexed at {out_csv}")


if __name__ == "__main__":
    OCRDatasetBuilder().run()
