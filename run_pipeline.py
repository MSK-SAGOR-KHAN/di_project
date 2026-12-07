import argparse
import asyncio
import sys
from pathlib import Path

from loguru import logger

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ai_models.yolo_detector import YOLO11ProductDetector
from config.settings import settings
from data_pipeline.dataset_builder import OpenFoodFactsDatasetBuilder
from data_pipeline.image_downloader import ResumableImageDownloader
from data_pipeline.ocr_dataset_builder import OCRDatasetBuilder
from data_pipeline.yolo_dataset_builder import YOLODatasetBuilder
from knowledge_base.build_knowledge_base import build_knowledge_base


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="End-to-End Dataset, OCR, YOLO11, and Knowledge Base Pipeline Runner"
    )
    parser.add_argument(
        "--bd-target",
        type=int,
        default=settings.TARGET_BD_PRODUCTS,
        help="Number of Bangladeshi/South Asian products to collect (default: 2500)",
    )
    parser.add_argument(
        "--intl-target",
        type=int,
        default=settings.TARGET_INTL_PRODUCTS,
        help="Number of International products to collect (default: 2500)",
    )
    parser.add_argument(
        "--skip-download",
        action="store_true",
        help="Skip downloading product images if already downloaded",
    )
    parser.add_argument(
        "--skip-ocr",
        action="store_true",
        help="Skip OCR crop dataset generation",
    )
    parser.add_argument(
        "--skip-yolo-data",
        action="store_true",
        help="Skip YOLO dataset generation",
    )
    parser.add_argument(
        "--train-yolo",
        action="store_true",
        help="Fine-tune YOLO11 model after building the YOLO dataset",
    )
    parser.add_argument(
        "--epochs",
        type=int,
        default=30,
        help="Number of YOLO11 training epochs when --train-yolo is enabled",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    settings.ensure_directories()
    settings.TARGET_BD_PRODUCTS = args.bd_target
    settings.TARGET_INTL_PRODUCTS = args.intl_target

    logger.info("=== Step 1/5: Building Verified Halal Ingredient Knowledge Base ===")
    kb_path = build_knowledge_base()
    logger.info(f"Knowledge Base ready at: {kb_path}")

    logger.info(
        f"=== Step 2/5: Collecting Dataset ({args.bd_target} BD + {args.intl_target} Intl) ==="
    )
    dataset_builder = OpenFoodFactsDatasetBuilder()
    dataset_builder.run()

    if not args.skip_download:
        logger.info("=== Step 3/5: Downloading & Verifying Product Images ===")
        downloader = ResumableImageDownloader()
        asyncio.run(downloader.run())

    if not args.skip_ocr:
        logger.info("=== Step 4/5: Generating Cropped OCR Dataset ===")
        ocr_builder = OCRDatasetBuilder()
        ocr_builder.run(max_images=args.bd_target + args.intl_target)

    if not args.skip_yolo_data:
        logger.info("=== Step 5/5: Generating YOLO11 Object Detection Dataset ===")
        yolo_builder = YOLODatasetBuilder()
        yolo_builder.run()

    if args.train_yolo:
        logger.info("=== Bonus Step: Training YOLO11 Detection Model ===")
        detector = YOLO11ProductDetector()
        detector.train(epochs=args.epochs)

    logger.info("All requested data engineering & training stages completed successfully.")


if __name__ == "__main__":
    main()
