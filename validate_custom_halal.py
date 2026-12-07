from pathlib import Path
import csv
import math

from ultralytics import YOLO

ROOT = Path(__file__).resolve().parent
MODEL_PATH = ROOT / "models_weights" / "yolo11_halal_best.pt"
RUN_DIR = ROOT / "models_weights" / "runs" / "yolo11_halal"

print("=" * 80)
print("CUSTOM YOLO11 HALAL MODEL VALIDATION")
print("=" * 80)
print("Model:", MODEL_PATH)
print("Run directory:", RUN_DIR)

if not MODEL_PATH.exists():
    raise FileNotFoundError(f"Model not found: {MODEL_PATH}")

model = YOLO(str(MODEL_PATH))
print("Model classes:", model.names)
print("Task:", model.task)

results_files = list(RUN_DIR.rglob("results.csv"))

if not results_files:
    print("\nNo results.csv found under:", RUN_DIR)
else:
    results_csv = results_files[0]
    print("\nTraining results file:", results_csv)

    with results_csv.open("r", encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))

    print("Logged epochs:", len(rows))

    if rows:
        print("\nAvailable metric columns:")
        print(", ".join(rows[0].keys()))

        metric_candidates = [
            "metrics/mAP50-95(B)",
            "metrics/mAP50(B)",
            "metrics/precision(B)",
            "metrics/recall(B)",
        ]

        for metric in metric_candidates:
            if metric in rows[0]:
                values = []
                for row in rows:
                    try:
                        value = float(row[metric])
                        if math.isfinite(value):
                            values.append((value, row))
                    except (TypeError, ValueError):
                        pass

                if values:
                    best_value, best_row = max(values, key=lambda item: item[0])
                    epoch = best_row.get("epoch", "?")
                    print(f"Best {metric}: {best_value:.6f} at epoch {epoch}")

        print("\nLast recorded row:")
        print(rows[-1])

# Search for a dataset YAML outside node_modules.
yaml_files = [
    path for path in ROOT.rglob("*.yaml")
    if "node_modules" not in path.parts
] + [
    path for path in ROOT.rglob("*.yml")
    if "node_modules" not in path.parts
       and path.name not in {"docker-compose.yml", "docker-compose.yaml"}
]

dataset_yaml = None

for path in yaml_files:
    try:
        text = path.read_text(encoding="utf-8", errors="ignore").lower()
        if "names:" in text and (
            "halal logo" in text
            or "ingredient area" in text
            or "nutrition table" in text
            or "barcode" in text
        ):
            dataset_yaml = path
            break
    except OSError:
        pass

if dataset_yaml is None:
    print("\nNo custom dataset YAML was found.")
    print("The results.csv report was completed, but actual model.val() was not run.")
    print("A dataset YAML with validation images and labels is required.")
else:
    print("\nDataset YAML:", dataset_yaml)

    try:
        import yaml

        config = yaml.safe_load(dataset_yaml.read_text(encoding="utf-8"))
        image_size = int(config.get("imgsz", 640)) if isinstance(config, dict) else 640
    except Exception:
        image_size = 640

    print("\nRunning actual validation on the custom model...")

    validation = model.val(
        data=str(dataset_yaml),
        split="val",
        imgsz=image_size,
        batch=4,
        device="cpu",
        project=str(ROOT / "runs"),
        name="custom_halal_validation",
        plots=True,
        verbose=True,
    )

    print("\n" + "=" * 80)
    print("ACTUAL VALIDATION RESULT")
    print("=" * 80)

    try:
        print("Precision:", validation.box.mp)
        print("Recall:", validation.box.mr)
        print("mAP50:", validation.box.map50)
        print("mAP50-95:", validation.box.map)
    except Exception as error:
        print("Validation completed, but metrics could not be read:", error)

    print("\nValidation outputs saved under:")
    print(ROOT / "runs" / "custom_halal_validation")
