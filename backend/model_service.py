"""
DermaScan Model Inference Service
Handles model loading, image preprocessing, and classification inference.
Strictly distinguishes real trained weights from development simulation mode.

Supported trained models (from the team's notebooks):
  * Xception  (PyTorch / timm)        -> backend/models/xception_ham10000.pth      (Trained models/pbl-xception.ipynb)
  * VGG16     (PyTorch / torchvision) -> backend/models/best_vgg16_ham10000.pth    (Trained models/pbl-vgg16.ipynb)
  * Any Keras model (.keras / .h5)    -> backend/models/dermascan_model.keras

All of them output 7 HAM10000 classes in alphabetical order:
  akiec, bcc, bkl, df, mel, nv, vasc
"""

import glob
import os
import io
import hashlib
from typing import Tuple, Dict, Any, List, Optional
from PIL import Image

from classes import HAM10000_CLASSES, DEFAULT_CLASS_ORDER
from schemas import PredictionDetail, ModelInfo, ProbabilityEntry

MODELS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models")

# Per-architecture settings. They must match the *eval* transforms used in the training notebooks.
MODEL_SPECS: Dict[str, Dict[str, Any]] = {
    "xception": {
        "framework": "pytorch",
        "display_name": "DermaScan-Xception",
        "architecture": "Xception (timm, fine-tuned on HAM10000)",
        "img_size": 299,
        "mean": [0.5, 0.5, 0.5],
        "std": [0.5, 0.5, 0.5],
        "default_files": [
            "xception_ham10000.pth",
            "ckpt_image_fold0.pth",
            "ckpt_image_fold1.pth",
            "ckpt_image_fold2.pth",
            "ckpt_image_fold3.pth",
            "ckpt_image_fold4.pth",
        ],
    },
    "vgg16": {
        "framework": "pytorch",
        "display_name": "DermaScan-VGG16",
        "architecture": "VGG16 (torchvision, fine-tuned on HAM10000)",
        "img_size": 224,
        "mean": [0.485, 0.456, 0.406],
        "std": [0.229, 0.224, 0.225],
        "default_files": ["best_vgg16_ham10000.pth", "vgg16_ham10000.pth"],
    },
    "keras": {
        "framework": "keras",
        "display_name": "DermaScan-Keras",
        "architecture": "Keras CNN (e.g. EfficientNetB0)",
        "img_size": 224,
        "default_files": ["dermascan_model.keras", "dermascan_model.h5"],
    },
}

# Order in which models are auto-detected when MODEL_PATH is not set (best test accuracy first).
AUTO_DETECT_ORDER = ["xception", "vgg16", "keras"]

# Environment configuration
MODEL_PATH_ENV = os.environ.get("MODEL_PATH", "").strip()
MODEL_ARCH_ENV = os.environ.get("MODEL_ARCH", "").strip().lower()
ENABLE_SIMULATION_DEV = os.environ.get("ENABLE_SIMULATION_DEV", "true").lower() in ("true", "1", "yes")

_model = None
_model_arch: Optional[str] = None
_model_path: Optional[str] = None
_model_load_attempted = False
_model_load_error: Optional[str] = None


def _resolve_path(path: str) -> str:
    """Relative paths are resolved against the backend folder, so it works from any cwd."""
    if os.path.isabs(path):
        return path
    backend_dir = os.path.dirname(os.path.abspath(__file__))
    candidate = os.path.join(backend_dir, path)
    if os.path.exists(candidate):
        return candidate
    # Also allow paths like "backend/models/x.pth" relative to the repo root
    return os.path.join(os.path.dirname(backend_dir), path)


def _guess_arch_from_filename(path: str) -> Optional[str]:
    name = os.path.basename(path).lower()
    if name.endswith((".keras", ".h5")):
        return "keras"
    if "xception" in name or "ckpt_image" in name:
        return "xception"
    if "vgg" in name:
        return "vgg16"
    return None


def find_model_file() -> Tuple[Optional[str], Optional[str]]:
    """Return (path, arch) of the model weights to load, or (None, None) if nothing is available."""
    if MODEL_PATH_ENV:
        path = _resolve_path(MODEL_PATH_ENV)
        arch = MODEL_ARCH_ENV or _guess_arch_from_filename(path)
        return (path, arch) if os.path.exists(path) else (None, None)

    archs = [MODEL_ARCH_ENV] if MODEL_ARCH_ENV in MODEL_SPECS else AUTO_DETECT_ORDER
    for arch in archs:
        for filename in MODEL_SPECS[arch]["default_files"]:
            path = os.path.join(MODELS_DIR, filename)
            if os.path.exists(path):
                return path, arch
    return None, None


def get_model_status() -> Dict[str, Any]:
    """Check whether a real trained model artifact is loaded and available."""
    path, arch = (_model_path, _model_arch) if _model is not None else find_model_file()
    spec = MODEL_SPECS.get(arch or "", {})
    loaded = _model is not None

    return {
        "is_model_loaded": loaded,
        "weights_file_exists": path is not None,
        "weights_path": path,
        "load_error": _model_load_error,
        "simulation_dev_enabled": ENABLE_SIMULATION_DEV,
        "model_name": spec.get("display_name", "DermaScan") if loaded else "DermaScan-Dev-Simulation",
        "model_version": "1.0.0" if loaded else "0.9.0-dev",
        "architecture": spec.get("architecture", "") if loaded else "Simulated-Dev-Heuristic",
    }


def _build_xception_head_wrapper(timm_module, hidden_dim: int, in_features: int, num_classes: int):
    """Build wrapper matching checkpoints saved as backbone.* + classifier.{1,4}.*."""
    import torch.nn as nn

    class XceptionClassifier(nn.Module):
        def __init__(self):
            super().__init__()
            try:
                self.backbone = timm_module.create_model("legacy_xception", pretrained=False, num_classes=0)
            except Exception:
                self.backbone = timm_module.create_model("xception", pretrained=False, num_classes=0)
            self.classifier = nn.Sequential(
                nn.Dropout(0.3),
                nn.Linear(in_features, hidden_dim),
                nn.ReLU(inplace=True),
                nn.Dropout(0.2),
                nn.Linear(hidden_dim, num_classes),
            )

        def forward(self, x):
            feats = self.backbone(x)
            return self.classifier(feats)

    return XceptionClassifier()


def _load_single_pytorch_checkpoint(path: str, arch: str):
    import torch
    import torch.nn as nn

    num_classes = len(DEFAULT_CLASS_ORDER)
    checkpoint = torch.load(path, map_location="cpu", weights_only=False)
    if isinstance(checkpoint, nn.Module):
        checkpoint.eval()
        return checkpoint

    state_dict = checkpoint
    if isinstance(checkpoint, dict):
        for key in ("state", "model_state_dict", "state_dict", "model"):
            if key in checkpoint and isinstance(checkpoint[key], dict):
                state_dict = checkpoint[key]
                break

    # Strip "module." prefix left by nn.DataParallel
    state_dict = {k.replace("module.", "", 1): v for k, v in state_dict.items()}

    if arch == "vgg16":
        from torchvision import models
        model = models.vgg16(weights=None)
        model.classifier[6] = nn.Linear(4096, num_classes)
    elif arch == "xception":
        import timm
        if "backbone.conv1.weight" in state_dict and "classifier.1.weight" in state_dict:
            hidden_dim, in_features = state_dict["classifier.1.weight"].shape
            model = _build_xception_head_wrapper(timm, hidden_dim, in_features, num_classes)
        else:
            try:
                model = timm.create_model("legacy_xception", pretrained=False, num_classes=num_classes)
            except Exception:
                model = timm.create_model("xception", pretrained=False, num_classes=num_classes)
    else:
        raise ValueError(f"Unknown PyTorch architecture '{arch}'.")

    model.load_state_dict(state_dict)
    model.eval()
    return model


def _load_pytorch_model(path: str, arch: str):
    # If auto-detected ckpt_image_fold0.pth (and no explicit MODEL_PATH), load all available folds as an ensemble
    basename = os.path.basename(path)
    if not MODEL_PATH_ENV and arch == "xception" and basename.startswith("ckpt_image_fold"):
        fold_paths = sorted(glob.glob(os.path.join(os.path.dirname(path), "ckpt_image_fold*.pth")))
        if len(fold_paths) > 1:
            return [_load_single_pytorch_checkpoint(p, arch) for p in fold_paths]
    return _load_single_pytorch_checkpoint(path, arch)


def try_load_model():
    """Attempt to load real trained model weights if present (only tried once)."""
    global _model, _model_arch, _model_path, _model_load_attempted, _model_load_error
    if _model_load_attempted:
        return _model
    _model_load_attempted = True

    path, arch = find_model_file()
    if path is None:
        _model_load_error = (
            f"No trained model found in {MODELS_DIR}. Expected one of: "
            + ", ".join(f for a in AUTO_DETECT_ORDER for f in MODEL_SPECS[a]["default_files"])
        )
        print(f"[DermaScan] {_model_load_error}")
        return None
    if arch not in MODEL_SPECS:
        _model_load_error = (
            f"Could not tell which architecture '{os.path.basename(path)}' is. "
            "Set MODEL_ARCH to one of: xception, vgg16, keras."
        )
        print(f"[DermaScan Error] {_model_load_error}")
        return None

    try:
        if MODEL_SPECS[arch]["framework"] == "pytorch":
            model = _load_pytorch_model(path, arch)
        else:
            import tensorflow as tf
            model = tf.keras.models.load_model(path)
        _model, _model_arch, _model_path = model, arch, path
        _model_load_error = None
        print(f"[DermaScan] Loaded {arch} model from {path}")
        return _model
    except ImportError as e:
        pkg = "torch, torchvision and timm" if MODEL_SPECS[arch]["framework"] == "pytorch" else "tensorflow"
        _model_load_error = f"Missing Python package for {arch} model ({e}). Install {pkg} (see backend/requirements-ml.txt)."
    except Exception as e:
        _model_load_error = f"Error loading model weights from {path}: {e}"
    print(f"[DermaScan Error] {_model_load_error}")
    return None


def preprocess_image(image_bytes: bytes) -> Image.Image:
    """Validate image bytes and convert to RGB PIL Image."""
    try:
        image = Image.open(io.BytesIO(image_bytes))
        image.verify()  # Verify integrity
        # Re-open after verify as per PIL documentation
        image = Image.open(io.BytesIO(image_bytes))
        if image.mode != "RGB":
            image = image.convert("RGB")
        return image
    except Exception as exc:
        raise ValueError(f"Invalid or corrupted image file: {str(exc)}") from exc


def _predict_probabilities(pil_img: Image.Image) -> List[float]:
    """Run the loaded model and return 7 softmax probabilities in DEFAULT_CLASS_ORDER."""
    import numpy as np

    spec = MODEL_SPECS[_model_arch]
    size = spec["img_size"]
    # Same as torchvision transforms.Resize((size, size)) used in the notebooks
    img = pil_img.resize((size, size), Image.Resampling.BILINEAR)
    arr = np.asarray(img, dtype=np.float32)

    if spec["framework"] == "pytorch":
        import torch
        arr = arr / 255.0
        arr = (arr - np.array(spec["mean"], dtype=np.float32)) / np.array(spec["std"], dtype=np.float32)
        tensor = torch.from_numpy(arr.transpose(2, 0, 1)).unsqueeze(0)
        models = _model if isinstance(_model, list) else [_model]
        with torch.inference_mode():
            probs = np.mean([torch.softmax(m(tensor), dim=1)[0].cpu().numpy() for m in models], axis=0)
    else:
        # Keras models are expected to contain their own preprocessing layer (e.g. EfficientNet)
        probs = _model.predict(np.expand_dims(arr, axis=0), verbose=0)[0]
        if not np.isclose(float(np.sum(probs)), 1.0, atol=1e-3):  # model outputs logits
            exp = np.exp(probs - np.max(probs))
            probs = exp / exp.sum()

    return [float(p) for p in probs]


def _build_prediction(probs_by_code: Dict[str, float]) -> PredictionDetail:
    probabilities = [
        ProbabilityEntry(
            code=code,
            name=HAM10000_CLASSES[code]["name"],
            probability=round(min(max(prob, 0.0), 1.0), 4),
            severity=HAM10000_CLASSES[code]["severity"],
        )
        for code, prob in probs_by_code.items()
    ]
    probabilities.sort(key=lambda x: x.probability, reverse=True)
    top = probabilities[0]
    meta = HAM10000_CLASSES[top.code]
    return PredictionDetail(
        class_name=meta["name"],
        class_code=top.code,
        confidence=top.probability,
        category=meta["category"],
        severity_hint=meta["severity"],
        description=meta["summary"],
        screening_guidance=meta["screening_guidance"],
        probabilities=probabilities,
    )


def run_inference(image_bytes: bytes, filename: str) -> Tuple[PredictionDetail, ModelInfo]:
    """
    Run prediction on the given image.
    If a real model is loaded, uses actual deep learning predictions.
    If no trained model artifact exists and development simulation is enabled,
    returns an explicitly labeled simulated result for end-to-end integration testing.
    """
    model = try_load_model()
    pil_img = preprocess_image(image_bytes)

    # 1. Real Model Inference Pipeline
    if model is not None:
        try:
            raw = _predict_probabilities(pil_img)
        except Exception as e:
            print(f"[DermaScan Inference Error] Real model execution failed: {e}")
            raise RuntimeError(f"Model inference failed: {str(e)}")

        if len(raw) != len(DEFAULT_CLASS_ORDER):
            raise RuntimeError(
                f"Model returned {len(raw)} outputs but DermaScan expects {len(DEFAULT_CLASS_ORDER)} HAM10000 classes."
            )
        prediction = _build_prediction(dict(zip(DEFAULT_CLASS_ORDER, raw)))
        spec = MODEL_SPECS[_model_arch]
        model_info = ModelInfo(
            name=spec["display_name"],
            version="1.0.0",
            architecture=spec["architecture"],
            is_simulated=False,
            notice=None,
        )
        return prediction, model_info

    # 2. Missing Model Artifact Handling
    if not ENABLE_SIMULATION_DEV:
        raise RuntimeError(
            f"Trained model is not available ({_model_load_error}) and ENABLE_SIMULATION_DEV is false."
        )

    # 3. Development-Only Preview Mode
    # Deterministic pseudo-probabilities from the image hash, clearly labelled as simulated.
    digest = hashlib.sha256(image_bytes).digest()
    primary_code = DEFAULT_CLASS_ORDER[digest[0] % len(DEFAULT_CLASS_ORDER)]
    primary_conf = 0.72 + (digest[1] % 220) / 1000.0  # 0.72 - 0.94

    other_codes = [c for c in DEFAULT_CLASS_ORDER if c != primary_code]
    weights = [digest[i + 2] + 1 for i in range(len(other_codes))]
    total = sum(weights)
    probs = {primary_code: primary_conf}
    for code, w in zip(other_codes, weights):
        probs[code] = (1.0 - primary_conf) * (w / total)

    model_info = ModelInfo(
        name="DermaScan-Dev-Simulation",
        version="0.9.0-dev",
        architecture="Simulated-Heuristic (Dev Preview Mode)",
        is_simulated=True,
        notice=(
            "DEVELOPMENT PREVIEW MODE: No trained model weights were found in backend/models "
            "(e.g. xception_ham10000.pth). This prediction is simulated for UI and API integration "
            "testing and must NOT be used for clinical evaluation."
        ),
    )
    return _build_prediction(probs), model_info