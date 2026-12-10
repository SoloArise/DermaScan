# DermaScan — AI-Assisted Skin Lesion Screening System

[![Academic PBL](https://img.shields.io/badge/Project-PBL%20Semester%203-teal.svg)](#)
[![Stack](https://img.shields.io/badge/Stack-React%2019%20%7C%20FastAPI%20%7C%20PyTorch%20Xception-16324F.svg)](#)
[![Dataset](https://img.shields.io/badge/Dataset-HAM10000%20%2F%20ISIC-0F766E.svg)](#)
[![License](https://img.shields.io/badge/License-Academic%20Evaluation-gray.svg)](#)

> **IMPORTANT NON-DIAGNOSTIC MEDICAL DISCLAIMER:**  
> DermaScan is an academic machine learning research demonstration and screening prototype developed for Semester 3 PBL (Project-Based Learning). It does **NOT** provide medical diagnoses, clinical staging, or treatment recommendations. The classification outputs and confidence percentages represent mathematical activations from a computer vision model trained on public benchmark data. Never disregard licensed medical advice or delay clinical evaluation by a board-certified dermatologist based on screening results from this software.

---

## 1. Project Overview

**DermaScan** is a modern, responsive digital health web application designed for computer-aided skin lesion screening. Users can upload dermoscopic images to evaluate them against a fine-tuned **PyTorch Xception** (`legacy_xception`, 5-fold ensemble) deep convolutional model trained on the 7 international **HAM10000** lesion classes (10,015 images):

1. **akiec** — Actinic Keratoses and Intraepithelial Carcinoma (Bowen's disease)
2. **bcc** — Basal Cell Carcinoma
3. **bkl** — Benign Keratosis-like Lesions (Seborrheic keratoses, solar lentigines)
4. **df** — Dermatofibroma
5. **mel** — Melanoma
6. **nv** — Melanocytic Nevi
7. **vasc** — Vascular Lesions (Angiomas, pyogenic granulomas)

The application provides a two-column desktop workflow, drag-and-drop file ingestion, client-side validation, full multiclass probability distributions, structured clinical screening protocols, and local scan session history.

---

## 2. Key Features

- **Responsive Healthcare SaaS Interface**: Tailored healthcare design system adhering to strict color contrast, Inter typography, 14–18px card radii, and subtle shadows.
- **Drag-and-Drop Ingestion**: Interactive drag-and-drop zone with instant local preview, file size/format validation (JPEG/PNG up to 10MB), and image replace/remove controls.
- **Multiclass Differential Probabilities**: Displays the primary predicted class and a sorted breakdown across all 7 HAM10000 classes.
- **5-Fold Xception Ensemble & Multi-Model Support**: Automatically detects and ensembles `ckpt_image_fold0.pth`–`ckpt_image_fold4.pth` (`299×299` RGB) or loads single-file checkpoints (`xception_ham10000.pth`, `best_vgg16_ham10000.pth`, or Keras `.keras`/`.h5`).
- **Responsible Medical Protocol**: Class-specific recommendations, clinical ABCDE melanoma criteria reference, and non-diagnostic alerts.
- **Honest Model State Transparency**: When trained deep learning weights are absent, the system operates in an explicit **Development Preview Mode** (`is_simulated: true`), ensuring frontend integration can be verified without presenting simulated values as clinical predictions.
- **Scan History & Persistence**: Reverse-chronological session history with thumbnail caching, search filtering, and deletion confirmation modal.
- **Single-Server & Dev Launchers**: FastAPI serves both the REST API and the built React app (`frontend/dist`) on port `8000` via `RUN_DERMASCAN.bat` / `start_app.*`, with Vite hot-reload available via `start_dev.*`.
- **Automated Test Coverage**: Vitest unit/component suite (21 tests) and Python `unittest` API suite (7 tests) covering validation, schemas, inference, and endpoints.

---

## 3. Technology Stack

### Frontend
- **Framework**: React 19 + TypeScript
- **Build Tool**: Vite 8
- **Styling**: Tailwind CSS v4 (via `@tailwindcss/vite`)
- **Icons**: Lucide React
- **Routing**: React Router v7
- **Testing**: Vitest + React Testing Library + jsdom

### Backend & ML Inference
- **Framework**: FastAPI (Python 3.10–3.14 compatible)
- **ASGI Server**: Uvicorn
- **Image Processing**: Pillow (PIL) + NumPy
- **Validation**: Pydantic v2
- **Deep Learning Inference**: PyTorch + `torchvision` + `timm` (`legacy_xception` / `xception` `299×299`, plus `VGG16` `224×224` and optional TensorFlow/Keras fallback)

### Training Notebooks (`Trained models/`)
- `Trained models/pbl-xception.ipynb` — PyTorch + `timm` Xception (`299×299`, lesion-grouped split, class-weighted loss, 80.8% held-out test accuracy)
- `Trained models/pbl-vgg16.ipynb` — PyTorch + `torchvision` VGG16 (`224×224`)
- `Trained models/ResNet.ipynb` — ResNet experiments
- `Trained models/Swin Transformer (Swin-B).ipynb` — Swin-B Transformer experiments

---

## 4. Prerequisites

- **Python**: `3.10+` (`3.14.4` verified) + `pip`
- **Node.js**: `v18.0.0` or later (`v25.9.0` verified, only needed for rebuilding or developing the React frontend)
- **npm**: `v9.0.0` or later

---

## 5. Quick Start & Installation

### Option A: One-Click Run on Windows (No Node.js needed)
The repository includes a pre-built `frontend/dist` served directly by FastAPI on a single port:
1. Double-click `RUN_DERMASCAN.bat` (see `HOW_TO_RUN.txt`).
2. It installs backend dependencies (and PyTorch CPU packages if `.pth` weights are present in `backend/models/`), starts FastAPI on `http://127.0.0.1:8000`, and opens `http://localhost:8000` in your browser.

### Option B: Build Frontend + Run Single Server
Run one of the unified launchers from the project root:
- Windows PowerShell: `.\start_app.ps1`
- Windows CMD: `start_app.bat`
- Linux / macOS: `./start_app.sh`

This builds `frontend/dist` (`npm run build`) and starts FastAPI at `http://127.0.0.1:8000` (API docs at `http://127.0.0.1:8000/docs`).

### Option C: Manual Development Setup (Frontend Hot Reload)
1. **Backend**:
   ```bash
   cd backend
   python -m pip install -r requirements.txt
   # Required for real PyTorch model inference (not needed for Dev Preview mode):
   python -m pip install -r requirements-ml.txt
   python -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload
   ```
2. **Frontend** (in a second terminal):
   ```bash
   cd frontend
   npm install
   # Ensure frontend/.env contains: VITE_API_BASE_URL=http://localhost:8000
   npm run dev
   ```
   Or launch both together on Windows using `start_dev.ps1` / `start_dev.bat`.

---

## 6. Environment Configuration

### Frontend (`frontend/.env`)
```env
# Backend endpoint base URL (only needed when running Vite dev server separately)
VITE_API_BASE_URL=http://localhost:8000
```

### Backend (OS Environment or `.env`)
```env
# Optional explicit path to a trained weights file (relative to backend/ or repo root)
# Leave unset to auto-detect weights in backend/models/
MODEL_PATH=models/xception_ham10000.pth

# Optional architecture override when auto-detection by filename is ambiguous: xception | vgg16 | keras
# MODEL_ARCH=xception

# Enable development simulation when model weights are not loaded (default: true)
ENABLE_SIMULATION_DEV=true
```

---

## 7. Connecting Trained ML Model Weights

`backend/model_service.py` auto-detects trained weights in `backend/models/` in the following priority order:

1. **Xception (Recommended — `299×299` RGB, `[-1, 1]` normalization)**
   - **5-Fold Ensemble**: Place `ckpt_image_fold0.pth` – `ckpt_image_fold4.pth` inside `backend/models/`. When `MODEL_PATH` is unset, all present `ckpt_image_fold*.pth` checkpoints are loaded and their Softmax probabilities are averaged.
   - **Single Checkpoint**: Place `xception_ham10000.pth` at `backend/models/xception_ham10000.pth`.
2. **VGG16 (`224×224` RGB, ImageNet normalization)**
   - Place `best_vgg16_ham10000.pth` (or `vgg16_ham10000.pth`) inside `backend/models/`.
3. **Keras (Optional — `224×224` RGB)**
   - Place `dermascan_model.keras` (or `dermascan_model.h5`) inside `backend/models/`.

All models must output 7 HAM10000 classes in alphabetical order:
`['akiec', 'bcc', 'bkl', 'df', 'mel', 'nv', 'vasc']`.

After placing the weights in `backend/models/` and restarting the server, `/api/v1/health` switches from `simulated_development` (**Dev Preview**) to `real_inference` (**Model Ready**).

---

## 8. API Contract Documentation

### Health Check
- **Endpoint**: `GET /api/v1/health`
- **Response (Real Inference Mode)**:
```json
{
  "status": "healthy",
  "is_model_loaded": true,
  "model_mode": "real_inference",
  "model_name": "DermaScan-Xception",
  "version": "1.0.0",
  "supported_classes": [
    { "code": "akiec", "name": "Actinic Keratosis / Intraepithelial Carcinoma", "category": "Pre-cancerous / Non-invasive" },
    { "code": "bcc", "name": "Basal Cell Carcinoma", "category": "Malignant Non-Melanoma" },
    { "code": "bkl", "name": "Benign Keratosis-like Lesions", "category": "Benign" },
    { "code": "df", "name": "Dermatofibroma", "category": "Benign" },
    { "code": "mel", "name": "Melanoma", "category": "Malignant Melanocytic" },
    { "code": "nv", "name": "Melanocytic Nevi", "category": "Benign" },
    { "code": "vasc", "name": "Vascular Lesions", "category": "Benign / Reactive" }
  ],
  "timestamp": "2026-12-10T11:26:52.425807+00:00"
}
```

### Lesion Prediction
- **Endpoint**: `POST /api/v1/predict`
- **Request**: `multipart/form-data` with field `file` (JPEG or PNG, max 10MB).
- **Response**:
```json
{
  "scan_id": "scan_d557a1d3683b",
  "created_at": "2026-12-10T11:26:52.425807+00:00",
  "prediction": {
    "class_name": "Basal Cell Carcinoma",
    "class_code": "bcc",
    "confidence": 0.779,
    "category": "Malignant Non-Melanoma",
    "severity_hint": "high",
    "description": "Basal cell carcinoma is the most common form of skin cancer...",
    "screening_guidance": "Timely specialist evaluation by a dermatologist is recommended...",
    "probabilities": [
      { "code": "bcc", "name": "Basal Cell Carcinoma", "probability": 0.779, "severity": "high" },
      { "code": "bkl", "name": "Benign Keratosis-like Lesions", "probability": 0.0541, "severity": "low" }
    ]
  },
  "model": {
    "name": "DermaScan-Xception",
    "version": "1.0.0",
    "architecture": "Xception (timm, fine-tuned on HAM10000)",
    "is_simulated": false,
    "notice": null
  },
  "filename": "lesion.jpg",
  "file_size_bytes": 2743,
  "image_data_url": "data:image/jpeg;base64,..."
}
```

### Scan History
- `GET /api/v1/scans`: Returns list of previous scans.
- `GET /api/v1/scans/{scan_id}`: Retrieves specific scan result.
- `DELETE /api/v1/scans/{scan_id}`: Purges scan record and cached preview.

---

## 9. Running Tests

### Backend Tests
Execute the Python integration test suite:
```bash
cd backend
python test_api.py
```
*Executes 7 integration tests covering health check, valid image upload, empty file handling (400), unsupported format handling (400), history retrieval, and record deletion.*

### Frontend Tests
Execute the Vitest component and validation test suite:
```bash
cd frontend
npm test
```
*Executes 21 unit tests across 3 test files covering file validation (type, size, empty files), formatting utilities, severity mapping, button loading/disabled states, alert components, prediction cards, and clinical protocol cards.*

---

## 10. Building for Production

To create an optimized production build of the frontend (which FastAPI serves automatically on port `8000`):
```bash
cd frontend
npm run build
```
The output bundle is generated in `frontend/dist/`.

---

## 11. Known Academic Limitations

1. **Benchmark Bias**: HAM10000 data reflects predominantly lighter skin phototypes (Fitzpatrick I–III). Predictions may show reduced performance on darker skin tones (Fitzpatrick IV–VI).
2. **Artifact Sensitivity**: Dense hair, surgical marker ink, specular glare, or severe motion blur may distort convolutional feature activations.
3. **Screening Prototype**: This software is not FDA/CE cleared for medical diagnosis and must never be used as a standalone diagnostic tool.
