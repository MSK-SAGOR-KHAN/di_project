import asyncio
import hashlib
import io
import json
from pathlib import Path
from typing import Dict, Set

import aiofiles
import httpx
import imagehash
import pandas as pd
from loguru import logger
from PIL import Image

from config.settings import settings


class ResumableImageDownloader:
    def __init__(self) -> None:
        settings.ensure_directories()
        self.checkpoint_path: Path = settings.DATA_DIR / "download_checkpoint.json"
        self.state = self._load_checkpoint()
        self.completed: Set[str] = set(self.state.get("completed", []))
        self.failed: Set[str] = set(self.state.get("failed", []))
        self.sha256_hashes: Set[str] = set(self.state.get("sha256_hashes", []))
        self.phashes: Set[str] = set(self.state.get("phashes", []))
        self._lock = asyncio.Lock()

    def _load_checkpoint(self) -> Dict:
        if self.checkpoint_path.exists():
            try:
                return json.loads(self.checkpoint_path.read_text(encoding="utf-8"))
            except Exception:
                pass
        return {"completed": [], "failed": [], "sha256_hashes": [], "phashes": []}

    def _save_checkpoint(self) -> None:
        tmp = self.checkpoint_path.with_suffix(".tmp")
        payload = {
            "completed": sorted(self.completed),
            "failed": sorted(self.failed),
            "sha256_hashes": sorted(self.sha256_hashes),
            "phashes": sorted(self.phashes),
        }
        tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        tmp.replace(self.checkpoint_path)

    async def _download_single(
        self,
        semaphore: asyncio.Semaphore,
        client: httpx.AsyncClient,
        barcode: str,
        url: str,
    ) -> None:
        dest_file = settings.IMAGES_DIR / f"{barcode}.jpg"
        if barcode in self.completed and dest_file.exists():
            return

        async with semaphore:
            try:
                resp = await client.get(url)
                resp.raise_for_status()
                raw_bytes = resp.content

                sha = hashlib.sha256(raw_bytes).hexdigest()
                with Image.open(io.BytesIO(raw_bytes)) as img:
                    img.verify()

                with Image.open(io.BytesIO(raw_bytes)) as img:
                    rgb = img.convert("RGB")
                    if rgb.width < 150 or rgb.height < 150:
                        async with self._lock:
                            self.failed.add(barcode)
                        return
                    phash_str = str(imagehash.phash(rgb))

                    async with self._lock:
                        if sha in self.sha256_hashes or phash_str in self.phashes:
                            self.completed.add(barcode)
                            return
                        self.sha256_hashes.add(sha)
                        self.phashes.add(phash_str)

                    out_buf = io.BytesIO()
                    rgb.save(out_buf, format="JPEG", quality=90)
                    jpeg_bytes = out_buf.getvalue()

                async with aiofiles.open(dest_file, "wb") as f:
                    await f.write(jpeg_bytes)

                async with self._lock:
                    self.completed.add(barcode)
                    if len(self.completed) % 50 == 0:
                        self._save_checkpoint()
                        logger.info(f"Downloaded & verified {len(self.completed)} product images...")

            except Exception:
                async with self._lock:
                    self.failed.add(barcode)

    async def run(self) -> None:
        products_csv = settings.PROCESSED_DIR / "products.csv"
        if not products_csv.exists():
            logger.error(f"Missing {products_csv}. Run dataset_builder.py first.")
            return

        df = pd.read_csv(products_csv, dtype={"barcode": str})
        rows = [
            (str(r["barcode"]).strip(), str(r["image_url"]).strip())
            for _, r in df.iterrows()
            if pd.notna(r.get("image_url")) and str(r.get("image_url")).startswith("http")
        ]

        semaphore = asyncio.Semaphore(settings.MAX_CONCURRENT_DOWNLOADS)
        headers = {"User-Agent": "HalalVerifyFYDP/1.0 (Image Downloader)"}

        async with httpx.AsyncClient(
            timeout=settings.REQUEST_TIMEOUT_SECONDS, follow_redirects=True, headers=headers
        ) as client:
            tasks = [self._download_single(semaphore, client, bc, url) for bc, url in rows]
            await asyncio.gather(*tasks)

        self._save_checkpoint()
        logger.info(
            f"Image download finished: {len(self.completed)} verified, {len(self.failed)} skipped/failed."
        )


if __name__ == "__main__":
    asyncio.run(ResumableImageDownloader().run())
