import hashlib
import json
from collections import Counter
from contextlib import asynccontextmanager
from typing import List
import pandas as pd
from fastapi import Depends, FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ai_models.pipeline import HalalVerificationPipeline
from backend.auth import (
    create_access_token,
    get_current_user, get_optional_user,
    hash_password,
    verify_password,
    require_admin
)
from backend.cache import hybrid_cache
from backend.database import AsyncSessionLocal, Base, engine, get_db
from backend.models import ScanHistory, SystemLog, User
from backend.schemas import (
    BarcodeVerifyRequest,
    IngredientsVerifyRequest,
    KnowledgeBaseUpsertRequest,
    ScanHistoryOut,
    SystemLogOut,
    TokenResponse,
    UserLoginRequest,
    UserOut,
    UserRegisterRequest,
    UserRoleUpdateRequest,
)
from config.settings import settings
from knowledge_base.build_knowledge_base import build_knowledge_base

pipeline = HalalVerificationPipeline()


async def seed_default_accounts() -> None:
    async with AsyncSessionLocal() as db:
        admin_res = await db.execute(select(User).where(User.email == "admin@halalverify.com"))
        if not admin_res.scalar_one_or_none():
            db.add(
                User(
                    username="admin",
                    email="admin@halalverify.com",
                    hashed_password=hash_password("Admin@1234"),
                    role="admin",
                    is_active=True,
                )
            )
        user_res = await db.execute(select(User).where(User.email == "user@halalverify.com"))
        if not user_res.scalar_one_or_none():
            db.add(
                User(
                    username="demo_user",
                    email="user@halalverify.com",
                    hashed_password=hash_password("User@1234"),
                    role="user",
                    is_active=True,
                )
            )
        db.add(
            SystemLog(
                level="INFO",
                module="startup",
                message="HalalVerify AI FastAPI backend initialized.",
                user_email="system",
            )
        )
        await db.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings.ensure_directories()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await seed_default_accounts()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

# Single, correct CORS configuration (the broken second one was removed).
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,  # Bearer tokens in headers, no cookies needed
    allow_methods=["*"],
    allow_headers=["*"],
)


def _need_user(user) -> User:
    if user is None:
        raise HTTPException(status_code=401, detail="Authentication required.")
    return user


@app.get("/")
async def root():
    return {"status": "ok", "service": settings.APP_NAME, "docs": "/docs"}


async def _record_scan(
    db: AsyncSession, user: User, result: dict, cached: bool
) -> dict:
    scan = ScanHistory(
        user_id=user.id,
        barcode=result.get("barcode", ""),
        product_name=result.get("product_name", "Scanned Product"),
        brand=result.get("brand", "Unknown Brand"),
        verdict=result["verdict"],
        confidence=result["confidence"],
        risk_score=result["risk_score"],
        explanation_summary=result["explanation"]["summary"],
        result_json=json.dumps(result),
    )
    db.add(scan)
    db.add(
        SystemLog(
            level="INFO",
            module="verify",
            message=f"Verified '{scan.product_name}' -> {scan.verdict} (cached={cached})",
            user_email=user.email,
        )
    )
    await db.commit()
    await db.refresh(scan)
    return {"scan_id": scan.id, "cached": cached, **result}


@app.get(f"{settings.API_V1_PREFIX}/health")
async def health_check():
    return {"status": "ok", "service": settings.APP_NAME, "version": settings.APP_VERSION}


@app.post(f"{settings.API_V1_PREFIX}/auth/register", response_model=TokenResponse)
async def register(payload: UserRegisterRequest, db: AsyncSession = Depends(get_db)):
    existing = await db.execute(
        select(User).where((User.email == payload.email)
                           | (User.username == payload.username))
    )
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=400, detail="Email or username is already registered.")

    user = User(
        username=payload.username,
        email=payload.email,
        hashed_password=hash_password(payload.password),
        role="user",
        is_active=True,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    token = create_access_token(user.id, user.email, user.role)
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@app.post(f"{settings.API_V1_PREFIX}/auth/login", response_model=TokenResponse)
async def login(payload: UserLoginRequest, db: AsyncSession = Depends(get_db)):
    res = await db.execute(select(User).where(User.email == payload.email))
    user = res.scalar_one_or_none()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=401, detail="Invalid email or password.")
    if not user.is_active:
        raise HTTPException(
            status_code=403, detail="Account has been suspended.")
    token = create_access_token(user.id, user.email, user.role)
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@app.post(f"{settings.API_V1_PREFIX}/verify/image")
async def verify_image(
    file: UploadFile = File(...),
    current_user: User = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db),
):
    current_user = _need_user(current_user)
    raw_bytes = await file.read()
    if not raw_bytes:
        raise HTTPException(
            status_code=400, detail="Empty image file uploaded.")

    cache_key = f"img:{hashlib.sha256(raw_bytes).hexdigest()}"
    cached_res = await hybrid_cache.get(cache_key)
    if cached_res:
        return await _record_scan(db, current_user, cached_res, cached=True)

    try:
        result = pipeline.verify_image_bytes(raw_bytes)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    await hybrid_cache.set(cache_key, result)
    return await _record_scan(db, current_user, result, cached=False)


@app.post(f"{settings.API_V1_PREFIX}/verify/barcode")
async def verify_barcode(
    payload: BarcodeVerifyRequest,
    current_user: User = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db),
):
    current_user = _need_user(current_user)
    cache_key = f"bc:{payload.barcode.strip()}"
    cached_res = await hybrid_cache.get(cache_key)
    if cached_res:
        return await _record_scan(db, current_user, cached_res, cached=True)

    result = pipeline.verify_barcode(payload.barcode)
    await hybrid_cache.set(cache_key, result)
    return await _record_scan(db, current_user, result, cached=False)


@app.post(f"{settings.API_V1_PREFIX}/verify/ingredients")
async def verify_ingredients(
    payload: IngredientsVerifyRequest,
    current_user: User = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db),
):
    current_user = _need_user(current_user)
    digest = hashlib.sha256(
        payload.ingredients_text.strip().lower().encode("utf-8")).hexdigest()
    cache_key = f"ing:{digest}"
    cached_res = await hybrid_cache.get(cache_key)
    if cached_res:
        return await _record_scan(db, current_user, cached_res, cached=True)

    result = pipeline.verify_ingredients(
        ingredients_text=payload.ingredients_text,
        product_name=payload.product_name,
        brand=payload.brand,
    )
    await hybrid_cache.set(cache_key, result)
    return await _record_scan(db, current_user, result, cached=False)


@app.get(f"{settings.API_V1_PREFIX}/history", response_model=List[ScanHistoryOut])
async def get_history(
    limit: int = Query(50, ge=1, le=200),
    current_user: User = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db),
):
    current_user = _need_user(current_user)
    res = await db.execute(
        select(ScanHistory)
        .where(ScanHistory.user_id == current_user.id)
        .order_by(desc(ScanHistory.created_at))
        .limit(limit)
    )
    return res.scalars().all()


@app.get(f"{settings.API_V1_PREFIX}/history/{{scan_id}}")
async def get_scan_detail(
    scan_id: int,
    current_user: User = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db),
):
    current_user = _need_user(current_user)
    res = await db.execute(
        select(ScanHistory).where(
            (ScanHistory.id == scan_id) & (
                ScanHistory.user_id == current_user.id)
        )
    )
    scan = res.scalar_one_or_none()
    if not scan:
        raise HTTPException(status_code=404, detail="Scan record not found.")
    return {"scan_id": scan.id, **json.loads(scan.result_json)}


@app.get(f"{settings.API_V1_PREFIX}/knowledge-base")
async def list_knowledge_base(q: str = "", status_filter: str = ""):
    kb_path = settings.PROCESSED_DIR / "knowledge_base.csv"
    if not kb_path.exists():
        build_knowledge_base()
    df = pd.read_csv(kb_path)
    if q.strip():
        ql = q.strip().lower()
        df = df[
            df["ingredient"].str.lower().str.contains(ql, na=False)
            | df["evidence"].str.lower().str.contains(ql, na=False)
        ]
    if status_filter.strip():
        df = df[df["status"] == status_filter.strip()]
    return {"total": len(df), "items": df.to_dict(orient="records")}


@app.post(f"{settings.API_V1_PREFIX}/knowledge-base")
async def upsert_knowledge_base(
    payload: KnowledgeBaseUpsertRequest,
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    kb_path = settings.PROCESSED_DIR / "knowledge_base.csv"
    if not kb_path.exists():
        build_knowledge_base()
    df = pd.read_csv(kb_path)
    key = payload.ingredient.strip().lower()
    df = df[df["ingredient"].str.lower() != key]
    new_row = pd.DataFrame(
        [
            {
                "ingredient": key,
                "status": payload.status,
                "evidence": payload.evidence.strip(),
                "reference": payload.reference.strip(),
                "source": payload.source.strip(),
                "confidence": payload.confidence,
            }
        ]
    )
    df = pd.concat([df, new_row], ignore_index=True).sort_values("ingredient")
    df.to_csv(kb_path, index=False, encoding="utf-8")
    pipeline.analyzer.reload()

    db.add(
        SystemLog(
            level="INFO",
            module="knowledge_base",
            message=f"Upserted KB rule '{key}' -> {payload.status}",
            user_email=admin_user.email,
        )
    )
    await db.commit()
    return {"status": "saved", "ingredient": key}


@app.get(f"{settings.API_V1_PREFIX}/admin/analytics")
async def admin_analytics(
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    total_scans = (await db.execute(select(func.count(ScanHistory.id)))).scalar() or 0
    total_users = (await db.execute(select(func.count(User.id)))).scalar() or 0

    scans_res = await db.execute(
        select(ScanHistory).order_by(desc(ScanHistory.created_at)).limit(500)
    )
    scans = scans_res.scalars().all()

    verdict_dist = {"Halal": 0, "Mushbooh": 0, "Haram": 0}
    flagged_counter: Counter = Counter()
    for s in scans:
        if s.verdict in verdict_dist:
            verdict_dist[s.verdict] += 1
        try:
            parsed = json.loads(s.result_json)
            for ing in parsed.get("ingredients", []):
                if ing.get("status") in ("Haram", "Mushbooh"):
                    flagged_counter[ing["matched_ingredient"]] += 1
        except Exception:
            pass

    products_csv = settings.PROCESSED_DIR / "products.csv"
    kb_csv = settings.PROCESSED_DIR / "knowledge_base.csv"
    bd_count = intl_count = total_products = 0
    if products_csv.exists():
        pdf = pd.read_csv(products_csv)
        total_products = len(pdf)
        bd_count = int((pdf["region_bucket"] == "Bangladesh").sum())
        intl_count = int((pdf["region_bucket"] == "International").sum())
    kb_count = len(pd.read_csv(kb_csv)) if kb_csv.exists() else 0

    return {
        "total_scans": total_scans,
        "total_users": total_users,
        "verdict_distribution": verdict_dist,
        "top_flagged_ingredients": [
            {"ingredient": k, "count": v} for k, v in flagged_counter.most_common(10)
        ],
        "dataset_stats": {
            "total_products": total_products,
            "bangladeshi_products": bd_count,
            "international_products": intl_count,
            "knowledge_base_entries": kb_count,
        },
    }


@app.get(f"{settings.API_V1_PREFIX}/admin/users", response_model=List[UserOut])
async def admin_list_users(
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(User).order_by(User.id))
    return res.scalars().all()


@app.patch(f"{settings.API_V1_PREFIX}/admin/users/{{user_id}}", response_model=UserOut)
async def admin_update_user(
    user_id: int,
    payload: UserRoleUpdateRequest,
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(User).where(User.id == user_id))
    target = res.scalar_one_or_none()
    if not target:
        raise HTTPException(status_code=404, detail="User not found.")
    target.role = payload.role
    target.is_active = payload.is_active
    db.add(
        SystemLog(
            level="WARN",
            module="admin_users",
            message=f"Updated user {target.email}: role={payload.role}, active={payload.is_active}",
            user_email=admin_user.email,
        )
    )
    await db.commit()
    await db.refresh(target)
    return target


@app.get(f"{settings.API_V1_PREFIX}/admin/dataset")
async def admin_dataset(
    region: str = "",
    limit: int = Query(50, ge=1, le=500),
    _: User = Depends(require_admin),
):
    products_csv = settings.PROCESSED_DIR / "products.csv"
    if not products_csv.exists():
        return {"total": 0, "items": []}
    df = pd.read_csv(products_csv, dtype={"barcode": str}).fillna("")
    if region.strip():
        df = df[df["region_bucket"] == region.strip()]
    return {"total": len(df), "items": df.head(limit).to_dict(orient="records")}


@app.post(f"{settings.API_V1_PREFIX}/admin/dataset/rebuild-kb")
async def admin_rebuild_kb(
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    build_knowledge_base()
    pipeline.analyzer.reload()
    db.add(
        SystemLog(
            level="INFO",
            module="knowledge_base",
            message="Reset default Halal Knowledge Base CSV.",
            user_email=admin_user.email,
        )
    )
    await db.commit()
    return {"status": "rebuilt"}


@app.get(f"{settings.API_V1_PREFIX}/admin/logs", response_model=List[SystemLogOut])
async def admin_logs(
    limit: int = Query(100, ge=1, le=500),
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(SystemLog).order_by(desc(SystemLog.created_at)).limit(limit))
    return res.scalars().all()


# Keep this LAST so it also covers CORS preflight responses.
@app.middleware("http")
async def pna_mw(req, call_next):
    res = await call_next(req)
    res.headers["Access-Control-Allow-Private-Network"] = "true"
    return res
