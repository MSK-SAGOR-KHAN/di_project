from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "AI-Based Halal Product Verification System"
    APP_VERSION: str = "1.0.0"
    API_V1_PREFIX: str = "/api/v1"

    BASE_DIR: Path = Path(__file__).resolve().parent.parent
    DATA_DIR: Path = BASE_DIR / "data"
    RAW_DIR: Path = DATA_DIR / "raw"
    PROCESSED_DIR: Path = DATA_DIR / "processed"
    IMAGES_DIR: Path = DATA_DIR / "images"
    OCR_DATASET_DIR: Path = DATA_DIR / "ocr_dataset"
    YOLO_DATASET_DIR: Path = DATA_DIR / "yolo_dataset"
    MODELS_DIR: Path = BASE_DIR / "models_weights"
    LOGS_DIR: Path = BASE_DIR / "logs"

    DATABASE_URL: str = f"sqlite+aiosqlite:///{(BASE_DIR / 'data' / 'halal_verify.db').as_posix()}"
    REDIS_URL: str = "redis://localhost:6379/0"
    CACHE_TTL_SECONDS: int = 3600

    SECRET_KEY: str = "halal-verify-fydp-super-secret-jwt-key-2026"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    TARGET_BD_PRODUCTS: int = 2500
    TARGET_INTL_PRODUCTS: int = 2500
    MAX_CONCURRENT_DOWNLOADS: int = 16
    REQUEST_TIMEOUT_SECONDS: float = 25.0

    YOLO_BASE_WEIGHTS: str = "yolo11n.pt"
    YOLO_TRAINED_WEIGHTS: Path = MODELS_DIR / "yolo11_halal_best.pt"
    YOLO_CONF_THRESHOLD: float = 0.25

    OCR_LANGUAGES: List[str] = ["en"]
    FUZZY_MATCH_THRESHOLD: float = 86.0

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    def ensure_directories(self) -> None:
        for directory in [
            self.DATA_DIR,
            self.RAW_DIR,
            self.PROCESSED_DIR,
            self.IMAGES_DIR,
            self.OCR_DATASET_DIR,
            self.OCR_DATASET_DIR / "crops" / "ingredients",
            self.OCR_DATASET_DIR / "crops" / "nutrition",
            self.OCR_DATASET_DIR / "crops" / "barcode",
            self.OCR_DATASET_DIR / "crops" / "product_name",
            self.YOLO_DATASET_DIR,
            self.MODELS_DIR,
            self.LOGS_DIR,
        ]:
            directory.mkdir(parents=True, exist_ok=True)


settings = Settings()
settings.ensure_directories()
