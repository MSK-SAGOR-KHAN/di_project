import json
import re
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Set

import httpx
import pandas as pd
from loguru import logger

from config.settings import settings


class OpenFoodFactsDatasetBuilder:
    BASE_SEARCH_URL = "https://world.openfoodfacts.org/api/v2/search"
    FIELDS = (
        "code,product_name,brands,countries_tags,categories,ingredients_text,"
        "nutriments,image_front_url,image_ingredients_url,image_nutrition_url,"
        "labels,last_modified_t"
    )

    BD_QUERIES = [
        {"countries_tags_en": "bangladesh"},
        {"countries_tags_en": "india"},
        {"brands_tags": "pran"},
        {"brands_tags": "aci"},
        {"brands_tags": "square"},
        {"brands_tags": "olympic"},
    ]

    INTL_COUNTRIES = [
        "united-kingdom",
        "united-states",
        "malaysia",
        "indonesia",
        "united-arab-emirates",
        "france",
    ]

    def __init__(self) -> None:
        settings.ensure_directories()
        self.seen_barcodes: Set[str] = set()
        self.products: List[Dict[str, Any]] = []
        self.ingredients_rows: List[Dict[str, Any]] = []
        self.metadata_rows: List[Dict[str, Any]] = []

    @staticmethod
    def _clean_text(value: Any) -> str:
        if not value:
            return ""
        return re.sub(r"\s+", " ", str(value)).strip()

    @staticmethod
    def _split_ingredients(ingredients_text: str) -> List[str]:
        cleaned = re.sub(r"\([^)]*\)", "", ingredients_text)
        parts = re.split(r"[,;•\n]+", cleaned)
        tokens = []
        for p in parts:
            t = re.sub(r"^[\d\.\s%\-:]+|[\.\s%]+$", "", p).strip().lower()
            if len(t) >= 2:
                tokens.append(t)
        return tokens

    def _parse_product(self, item: Dict[str, Any], region_bucket: str) -> bool:
        barcode = re.sub(r"\D", "", str(item.get("code", "")))
        if len(barcode) < 8 or barcode in self.seen_barcodes:
            return False

        product_name = self._clean_text(item.get("product_name"))
        ingredients_text = self._clean_text(item.get("ingredients_text"))
        image_url = self._clean_text(item.get("image_front_url"))

        if not product_name or not ingredients_text or not image_url:
            return False

        brand = self._clean_text(item.get("brands")) or "Unknown Brand"
        countries = ", ".join(
            [c.replace("en:", "") for c in (item.get("countries_tags") or [])]
        )
        category = self._clean_text(item.get("categories")).split(",")[0] or "Packaged Food"

        nutriments = item.get("nutriments") or {}
        nutrition_summary = {
            "energy_kcal_100g": nutriments.get("energy-kcal_100g"),
            "fat_100g": nutriments.get("fat_100g"),
            "carbohydrates_100g": nutriments.get("carbohydrates_100g"),
            "sugars_100g": nutriments.get("sugars_100g"),
            "proteins_100g": nutriments.get("proteins_100g"),
            "salt_100g": nutriments.get("salt_100g"),
        }

        self.seen_barcodes.add(barcode)
        self.products.append(
            {
                "barcode": barcode,
                "product_name": product_name,
                "brand": brand,
                "country": countries or region_bucket,
                "region_bucket": region_bucket,
                "category": category,
                "ingredients": ingredients_text,
                "nutrition": json.dumps(nutrition_summary),
                "image_url": image_url,
                "image_ingredients_url": self._clean_text(item.get("image_ingredients_url")),
                "image_nutrition_url": self._clean_text(item.get("image_nutrition_url")),
            }
        )

        for idx, token in enumerate(self._split_ingredients(ingredients_text), start=1):
            self.ingredients_rows.append(
                {
                    "barcode": barcode,
                    "ingredient_order": idx,
                    "ingredient_name": token,
                }
            )

        self.metadata_rows.append(
            {
                "barcode": barcode,
                "source": "Open Food Facts",
                "license": "ODbL (Open Database License)",
                "labels": self._clean_text(item.get("labels")),
                "last_modified_t": item.get("last_modified_t") or 0,
                "collected_at_utc": datetime.now(timezone.utc).isoformat(),
            }
        )
        return True

    def _fetch_query_batch(
        self,
        client: httpx.Client,
        query_params: Dict[str, Any],
        region_bucket: str,
        target_count: int,
        max_pages: int = 35,
    ) -> int:
        collected = 0
        for page in range(1, max_pages + 1):
            if collected >= target_count:
                break
            params = {
                "action": "process",
                "json": 1,
                "page": page,
                "page_size": 100,
                "fields": self.FIELDS,
                **query_params,
            }
            try:
                resp = client.get(self.BASE_SEARCH_URL, params=params)
                resp.raise_for_status()
                payload = resp.json()
                raw_products = payload.get("products") or []
                if not raw_products:
                    break
                for item in raw_products:
                    if collected >= target_count:
                        break
                    if self._parse_product(item, region_bucket):
                        collected += 1
                logger.info(
                    f"[{region_bucket}] Page {page}: collected {collected}/{target_count} products"
                )
                time.sleep(0.35)
            except Exception as exc:
                logger.warning(f"[{region_bucket}] Page {page} request warning: {exc}")
                time.sleep(1.5)
        return collected

    def run(self) -> None:
        headers = {"User-Agent": "HalalVerifyFYDP/1.0 (Research Dataset Builder)"}
        with httpx.Client(timeout=settings.REQUEST_TIMEOUT_SECONDS, headers=headers) as client:
            bd_collected = 0
            for q in self.BD_QUERIES:
                if bd_collected >= settings.TARGET_BD_PRODUCTS:
                    break
                remaining = settings.TARGET_BD_PRODUCTS - bd_collected
                bd_collected += self._fetch_query_batch(
                    client, q, "Bangladesh", remaining, max_pages=25
                )

            intl_collected = 0
            per_country = max(1, settings.TARGET_INTL_PRODUCTS // len(self.INTL_COUNTRIES))
            for country in self.INTL_COUNTRIES:
                if intl_collected >= settings.TARGET_INTL_PRODUCTS:
                    break
                remaining = min(per_country + 50, settings.TARGET_INTL_PRODUCTS - intl_collected)
                q = {"countries_tags_en": country}
                intl_collected += self._fetch_query_batch(
                    client, q, "International", remaining, max_pages=20
                )

        products_df = pd.DataFrame(self.products)
        ingredients_df = pd.DataFrame(self.ingredients_rows)
        metadata_df = pd.DataFrame(self.metadata_rows)

        products_df.to_csv(settings.PROCESSED_DIR / "products.csv", index=False, encoding="utf-8")
        ingredients_df.to_csv(
            settings.PROCESSED_DIR / "ingredients.csv", index=False, encoding="utf-8"
        )
        metadata_df.to_csv(settings.PROCESSED_DIR / "metadata.csv", index=False, encoding="utf-8")

        logger.info(
            f"Dataset export complete: {len(products_df)} products, "
            f"{len(ingredients_df)} ingredient rows saved in {settings.PROCESSED_DIR}"
        )


if __name__ == "__main__":
    OpenFoodFactsDatasetBuilder().run()
