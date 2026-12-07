# Installation & Deployment Guide

## 1. Prerequisites
- Python 3.10 – 3.12
- Node.js 18.x / 20.x / 24.x
- libzbar0 (Linux/macOS; bundled automatically on Windows)

## 2. One-Command Setup
- **Windows:** `setup_and_run.bat`
- **Linux / macOS:** `chmod +x setup_and_run.sh && ./setup_and_run.sh`

## 3. Dataset & Model Training
```bash
python run_pipeline.py --bd-target 2500 --intl-target 2500 --train-yolo --epochs 30
```
