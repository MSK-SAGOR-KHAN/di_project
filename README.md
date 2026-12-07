# AI-Based Halal Product Verification System Using Computer Vision, OCR, Knowledge Base and Explainable AI

A complete, production-ready Final Year Design Project (FYDP) that automatically verifies whether packaged food products are **Halal**, **Mushbooh (Doubtful)**, or **Haram** using multimodal Computer Vision (**YOLO11**), Optical Character Recognition (**EasyOCR** + **pyzbar**), an Islamic Dietary Jurisprudence **Knowledge Base & Rule Engine**, and **SHAP Explainable AI (XAI)**.

---

## Key Capabilities

1. **Automated 5,000+ Product Dataset Builder (`data_pipeline/dataset_builder.py`)**
   - Collects **2,500 Bangladeshi / South Asian** and **2,500 International** packaged food products from the Open Food Facts API under the **Open Database License (ODbL)**.
   - Exports normalized relational CSVs: `products.csv`, `ingredients.csv`, `metadata.csv`, and `knowledge_base.csv`.
2. **Resumable Deduplicated Image Downloader (`data_pipeline/image_downloader.py`)**
   - Asynchronous downloader with Pillow image integrity checks, exact **SHA-256** and perceptual **pHash** deduplication, and atomic JSON checkpointing for seamless resumption after interruption.
3. **Automated OCR & YOLO11 Dataset Generators (`data_pipeline/ocr_dataset_builder.py`, `data_pipeline/yolo_dataset_builder.py`)**
   - Automatically crops `ingredients`, `nutrition`, `barcode`, and `product_name` regions for OCR training.
   - Generates train/val/test YOLO11 annotations across 5 classes: `Product`, `Ingredient Area`, `Nutrition Table`, `Halal Logo`, and `Barcode`.
4. **Multimodal AI Inference & Explainable AI (`ai_models/`)**
   - **YOLO11** object detection + **EasyOCR** CLAHE-enhanced text extraction + **RapidFuzz** ingredient & E-code matching + **Fiqh Rule Engine** + **SHAP LinearExplainer** feature & token attributions with annotated bounding-box overlays.
5. **FastAPI REST Backend (`backend/`)**
   - Async SQLAlchemy + SQLite/PostgreSQL persistence, JWT RBAC authentication, Redis + TTL in-memory hybrid caching, request audit logging, and interactive Swagger UI (`/docs`).
6. **React Native Android App (`mobile_app/`)**
   - Live camera capture & barcode scanning, gallery picker, manual ingredient verification, SHAP XAI explanations, offline scan caching via AsyncStorage, scan history, and Dark Mode.
7. **React Admin Control Center (`admin_dashboard/`)**
   - Real-time analytics dashboard, dataset & Halal Knowledge Base CRUD manager, user role/access control, and system audit log viewer.

---

## Quick Start

### Windows
```bat
setup_and_run.bat
```

### Linux / macOS
```bash
chmod +x setup_and_run.sh
./setup_and_run.sh
```

### Run the 5,000+ Dataset, OCR & YOLO11 Pipeline
```bash
python run_pipeline.py --bd-target 2500 --intl-target 2500 --train-yolo --epochs 30
```

### Default Credentials
- **Admin Portal (`http://localhost:5173`)**: `admin@halalverify.com` / `Admin@1234`
- **Mobile App (`http://localhost:8000/docs`)**: `user@halalverify.com` / `User@1234`
