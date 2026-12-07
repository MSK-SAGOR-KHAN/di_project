import json
import re
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Tuple

import httpx
import pandas as pd
from loguru import logger

from config.settings import settings

SEARCH_URL = "https://search.openfoodfacts.org/search"
OFF_BASE = "https://world.openfoodfacts.org"

# (region_bucket, source_type, query_or_slug)
SOURCES: List[Tuple[str, str, str]] = [('Bangladesh', 'category', 'spices'), ('Bangladesh', 'category', 'rice'), ('Bangladesh', 'category', 'tea'), ('Bangladesh', 'category', 'sweets'), ('Bangladesh', 'category', 'biscuits'), ('Bangladesh', 'category', 'juices-and-nectars'), ('Bangladesh', 'category', 'dairy'), ('Bangladesh', 'category', 'cereals-and-potatoes'), ('Bangladesh', 'category', 'sauces'), ('Bangladesh', 'category', 'dried-products'), ('Bangladesh', 'category', 'condiments'), ('Bangladesh', 'category', 'honeys'), ('Bangladesh', 'category', 'jams'), ('Bangladesh', 'category', 'pastas'), ('Bangladesh', 'brand', 'nestle'), ('Bangladesh', 'brand', 'unilever'), ('Bangladesh', 'brand', 'danish'), ('Bangladesh', 'brand', 'fresh'), ('Bangladesh', 'brand', 'aci'), ('Bangladesh', 'brand', 'radhuni')] + [
    ("Bangladesh", "country", "bangladesh"),
    ("Bangladesh", "search", "bangladesh"),
    ("Bangladesh", "brand", "pran"),
    ("Bangladesh", "search", "pran"),
    ("Bangladesh", "brand", "aci"),
    ("Bangladesh", "brand", "square"),
    ("Bangladesh", "brand", "olympic"),
    ("Bangladesh", "search", "dhaka"),
    ("Bangladesh", "country", "india"),
    ("Bangladesh", "country", "pakistan"),
    ("Bangladesh", "label", "halal"),
    ("Bangladesh", "search", "halal"),
    ("International", "country", "malaysia"),
    ("International", "country", "indonesia"),
    ("International", "country", "united-arab-emirates"),
    ("International", "country", "saudi-arabia"),
    ("International", "country", "united-kingdom"),
    ("International", "country", "united-states"),
    ("International", "country", "france"),
    ("International", "category", "biscuits-and-cakes"),
    ("International", "category", "snacks"),
    ("International", "category", "beverages"),
    ("International", "category", "chocolates"),
    ("International", "category", "noodles"),
]


def clean_text(val: Any) -> str:
    if not val:
        return ""
    if isinstance(val, list):
        val = ", ".join(str(v) for v in val if v)
    return re.sub(r"\s+", " ", str(val)).strip()


def split_ingredients(text: str) -> List[str]:
    cleaned = re.sub(r"\([^)]*\)", "", text)
    parts = re.split(r"[,;•\n]+", cleaned)
    out = []
    for p in parts:
        t = re.sub(r"^[\d\.\s%\-:]+|[\.\s%]+$", "", p).strip().lower()
        if len(t) >= 2:
            out.append(t)
    return out


def load_existing():
    p_path = settings.PROCESSED_DIR / "products.csv"
    i_path = settings.PROCESSED_DIR / "ingredients.csv"
    m_path = settings.PROCESSED_DIR / "metadata.csv"

    products = pd.read_csv(p_path, dtype={"barcode": str}).to_dict("records") if p_path.exists() else []
    ingredients = pd.read_csv(i_path, dtype={"barcode": str}).to_dict("records") if i_path.exists() else []
    metadata = pd.read_csv(m_path, dtype={"barcode": str}).to_dict("records") if m_path.exists() else []
    seen = {str(r["barcode"]).strip() for r in products if r.get("barcode")}
    return products, ingredients, metadata, seen


def save_all(products, ingredients, metadata):
    pd.DataFrame(products).to_csv(settings.PROCESSED_DIR / "products.csv", index=False, encoding="utf-8")
    pd.DataFrame(ingredients).to_csv(settings.PROCESSED_DIR / "ingredients.csv", index=False, encoding="utf-8")
    pd.DataFrame(metadata).to_csv(settings.PROCESSED_DIR / "metadata.csv", index=False, encoding="utf-8")


def fetch_items(client: httpx.Client, kind: str, slug: str, page: int) -> List[Dict[str, Any]]:
    # 1) Try Search-a-licious API (plain q without strict fields param)
    try:
        r = client.get(SEARCH_URL, params={"q": slug.replace("-", " "), "page": page, "page_size": 100})
        if r.status_code == 200:
            hits = r.json().get("hits") or []
            if hits:
                return hits
        else:
            logger.warning(f"Search API HTTP {r.status_code} for '{slug}' p.{page}, trying cached JSON...")
    except Exception as exc:
        logger.warning(f"Search API timeout/err for '{slug}' p.{page}: {type(exc).__name__}")

    # 2) Fallback to Varnish-cached taxonomy JSON (/country/..., /brand/..., /label/..., /category/...)
    tax_kind = "category" if kind == "search" else kind
    url = f"{OFF_BASE}/{tax_kind}/{slug}/{page}.json"
    try:
        r2 = client.get(url)
        if r2.status_code == 200:
            prods = r2.json().get("products") or []
            if prods:
                return prods
        else:
            logger.warning(f"Cached JSON HTTP {r2.status_code} for {url}")
    except Exception as exc:
        logger.warning(f"Cached JSON err for {url}: {type(exc).__name__}")

    return []


def main(bd_target: int = 2500, intl_target: int = 2500):
    settings.ensure_directories()
    products, ingredients, metadata, seen = load_existing()

    bd_count = sum(1 for r in products if r.get("region_bucket") == "Bangladesh")
    intl_count = sum(1 for r in products if r.get("region_bucket") == "International")
    logger.info(f"Loaded existing: {len(products)} total (BD: {bd_count}, Intl: {intl_count})")

    headers = {"User-Agent": "HalalVerifyFYDP/1.0 (contact@halalverify.org)"}
    with httpx.Client(timeout=15.0, headers=headers, follow_redirects=True) as client:
        for bucket, kind, slug in SOURCES:
            target = bd_target if bucket == "Bangladesh" else intl_target
            cur_count = sum(1 for r in products if r.get("region_bucket") == bucket)
            if cur_count >= target:
                continue

            fail_streak = 0
            for page in range(1, 35):
                if cur_count >= target:
                    break
                items = fetch_items(client, kind, slug, page)
                if not items:
                    fail_streak += 1
                    if fail_streak >= 2:
                        logger.info(f"Moving to next source after '{slug}' (no more items)")
                        break
                    continue

                fail_streak = 0
                added = 0
                for item in items:
                    if cur_count >= target:
                        break
                    bc = re.sub(r"\D", "", str(item.get("code", "")))
                    if len(bc) < 8 or bc in seen:
                        continue
                    name = clean_text(item.get("product_name"))
                    ing = clean_text(item.get("ingredients_text"))
                    img = clean_text(item.get("image_front_url") or item.get("image_url"))
                    if not name or not ing or not img:
                        continue

                    seen.add(bc)
                    nutr = item.get("nutriments") or {}
                    nutr_json = json.dumps({
                        "energy_kcal_100g": nutr.get("energy-kcal_100g"),
                        "fat_100g": nutr.get("fat_100g"),
                        "carbohydrates_100g": nutr.get("carbohydrates_100g"),
                        "sugars_100g": nutr.get("sugars_100g"),
                        "proteins_100g": nutr.get("proteins_100g"),
                        "salt_100g": nutr.get("salt_100g"),
                    })
                    countries = ", ".join(c.replace("en:", "") for c in (item.get("countries_tags") or []))
                    cat = clean_text(item.get("categories")).split(",")[0] or "Packaged Food"

                    products.append({
                        "barcode": bc,
                        "product_name": name,
                        "brand": clean_text(item.get("brands")) or "Unknown Brand",
                        "country": countries or bucket,
                        "region_bucket": bucket,
                        "category": cat,
                        "ingredients": ing,
                        "nutrition": nutr_json,
                        "image_url": img,
                        "image_ingredients_url": clean_text(item.get("image_ingredients_url")),
                        "image_nutrition_url": clean_text(item.get("image_nutrition_url")),
                    })
                    for idx, tok in enumerate(split_ingredients(ing), start=1):
                        ingredients.append({
                            "barcode": bc,
                            "ingredient_order": idx,
                            "ingredient_name": tok,
                        })
                    metadata.append({
                        "barcode": bc,
                        "source": "Open Food Facts",
                        "license": "ODbL (Open Database License)",
                        "labels": clean_text(item.get("labels")),
                        "last_modified_t": item.get("last_modified_t") or 0,
                        "collected_at_utc": datetime.now(timezone.utc).isoformat(),
                    })
                    cur_count += 1
                    added += 1

                save_all(products, ingredients, metadata)
                logger.info(f"[{bucket} | {slug}] p.{page}: +{added} -> {cur_count}/{target} (Total: { len(products) })")
                time.sleep(0.2)

    save_all(products, ingredients, metadata)
    logger.info(f"DONE! Total products: {len(products)}")


if __name__ == "__main__":
    main(2500, 2500)
