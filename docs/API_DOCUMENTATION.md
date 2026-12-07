# REST API Documentation
Base URL: `http://localhost:8000/api/v1` | Swagger UI: `http://localhost:8000/docs`

- `POST /auth/register` — Register user
- `POST /auth/login` — Authenticate user/admin & retrieve JWT
- `POST /verify/image` — Multimodal YOLO11 + EasyOCR + SHAP verification
- `POST /verify/barcode` — Barcode verification
- `POST /verify/ingredients` — Raw ingredient text verification
- `GET /history` — User scan history
- `GET /knowledge-base` — Search verified Halal ingredients & E-codes
- `GET /admin/analytics` — System analytics KPIs
