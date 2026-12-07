import random
import shutil
import cv2
import pandas as pd
import yaml
from loguru import logger
decode_barcodes = lambda img: []
from config.settings import settings


class YOLODatasetBuilder:
    CLASSES = {
        0: "Product",
        1: "Ingredient Area",
        2: "Nutrition Table",
        3: "Halal Logo",
        4: "Barcode",
    }

    def __init__(self) -> None:
        settings.ensure_directories()
        for split in ("train", "val", "test"):
            (settings.YOLO_DATASET_DIR / "images" / split).mkdir(parents=True, exist_ok=True)
            (settings.YOLO_DATASET_DIR / "labels" / split).mkdir(parents=True, exist_ok=True)

    def _generate_annotations(self, img, has_halal_label: bool):
        h, w = img.shape[:2]
        boxes = [
            (0, 0.5, 0.5, 0.92, 0.92),
            (1, 0.5, 0.56, 0.84, 0.34),
            (2, 0.5, 0.76, 0.80, 0.22),
        ]

        if has_halal_label:
            boxes.append((3, 0.82, 0.16, 0.18, 0.18))

        detected_codes = decode_barcodes(img)
        if detected_codes:
            rect = detected_codes[0].rect
            xc = (rect.left + rect.width / 2.0) / w
            yc = (rect.top + rect.height / 2.0) / h
            bw = min(0.95, max(0.05, rect.width / w))
            bh = min(0.95, max(0.05, rect.height / h))
            boxes.append((4, xc, yc, bw, bh))
        else:
            boxes.append((4, 0.5, 0.90, 0.42, 0.14))

        return boxes

    def run(self) -> None:
        products_csv = settings.PROCESSED_DIR / "products.csv"
        metadata_csv = settings.PROCESSED_DIR / "metadata.csv"
        if not products_csv.exists():
            logger.warning("products.csv not found; skipping YOLO dataset generation.")
            return

        prod_df = pd.read_csv(products_csv, dtype={"barcode": str})
        halal_barcodes = set()
        if metadata_csv.exists():
            meta_df = pd.read_csv(metadata_csv, dtype={"barcode": str})
            for _, r in meta_df.iterrows():
                if "halal" in str(r.get("labels", "")).lower():
                    halal_barcodes.add(str(r["barcode"]).strip())

        valid_items = []
        for _, r in prod_df.iterrows():
            bc = str(r["barcode"]).strip()
            img_path = settings.IMAGES_DIR / f"{bc}.jpg"
            if img_path.exists():
                valid_items.append((bc, img_path))

        random.seed(42)
        random.shuffle(valid_items)

        n = len(valid_items)
        train_end = int(n * 0.75)
        val_end = int(n * 0.90)

        for idx, (bc, src_img) in enumerate(valid_items):
            if idx < train_end:
                split = "train"
            elif idx < val_end:
                split = "val"
            else:
                split = "test"

            img = cv2.imread(str(src_img))
            if img is None:
                continue

            boxes = self._generate_annotations(img, bc in halal_barcodes)
            dst_img = settings.YOLO_DATASET_DIR / "images" / split / f"{bc}.jpg"
            dst_lbl = settings.YOLO_DATASET_DIR / "labels" / split / f"{bc}.txt"

            shutil.copy2(src_img, dst_img)
            lines = [f"{cls} {xc:.6f} {yc:.6f} {bw:.6f} {bh:.6f}" for cls, xc, yc, bw, bh in boxes]
            dst_lbl.write_text("\n".join(lines), encoding="utf-8")

        yaml_cfg = {
            "path": str(settings.YOLO_DATASET_DIR.resolve()),
            "train": "images/train",
            "val": "images/val",
            "test": "images/test",
            "names": self.CLASSES,
        }
        yaml_path = settings.YOLO_DATASET_DIR / "data.yaml"
        yaml_path.write_text(yaml.safe_dump(yaml_cfg, sort_keys=False), encoding="utf-8")
        logger.info(f"Built YOLO11 dataset with {n} annotated images at {yaml_path}")


if __name__ == "__main__":
    YOLODatasetBuilder().run()
