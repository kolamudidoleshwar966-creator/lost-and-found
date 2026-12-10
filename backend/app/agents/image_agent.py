import math
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np
from PIL import Image

from app.services.file_storage import resolve_upload_path


class ImageIntelligenceAgent:
    """
    AI Image Intelligence Agent:
    - Preprocesses uploaded photos using OpenCV (resize, HSV color stats, Canny edges, ORB).
    - Generates CLIP (openai/clip-vit-base-patch32) embeddings when model weights are available.
    - Falls back cleanly to a clearly labelled OpenCV HSV + Spatial Grid + Edge/HOG descriptor
      if CLIP is unavailable or offline.
    """

    CLIP_MODEL_ID = "openai/clip-vit-base-patch32"

    def __init__(self) -> None:
        self._clip_model = None
        self._clip_processor = None
        self._clip_attempted = False
        self._clip_available = False

    def _try_load_clip(self) -> bool:
        if self._clip_attempted:
            return self._clip_available
        self._clip_attempted = True

        if os.environ.get("LFD_DISABLE_CLIP", "").lower() in {"1", "true", "yes"}:
            return False

        try:
            from transformers import CLIPModel, CLIPProcessor  # type: ignore

            allow_download = os.environ.get("LFD_AUTO_DOWNLOAD_MODELS", "false").lower() in {
                "1",
                "true",
                "yes",
            }
            self._clip_processor = CLIPProcessor.from_pretrained(
                self.CLIP_MODEL_ID, local_files_only=not allow_download
            )
            self._clip_model = CLIPModel.from_pretrained(
                self.CLIP_MODEL_ID, local_files_only=not allow_download
            )
            self._clip_model.eval()
            self._clip_available = True
        except Exception:
            self._clip_available = False
        return self._clip_available

    @property
    def active_model_label(self) -> str:
        if self._try_load_clip():
            return f"CLIP ({self.CLIP_MODEL_ID})"
        return "Fallback: OpenCV HSV + Spatial Edge Descriptor"

    @staticmethod
    def _l2_normalize(vec: np.ndarray) -> np.ndarray:
        norm = float(np.linalg.norm(vec))
        if norm < 1e-12:
            return vec
        return vec / norm

    @staticmethod
    def _dominant_color_name(bgr: np.ndarray) -> List[str]:
        hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
        mean_h, mean_s, mean_v = float(np.mean(hsv[:, :, 0])), float(np.mean(hsv[:, :, 1])), float(np.mean(hsv[:, :, 2]))
        colors: List[str] = []
        if mean_v < 55:
            colors.append("black/dark")
        elif mean_s < 40 and mean_v > 180:
            colors.append("white/silver")
        elif mean_s < 45:
            colors.append("gray")

        # Dominant chromatic hues among saturated pixels
        sat_mask = hsv[:, :, 1] > 50
        if np.any(sat_mask):
            hues = hsv[:, :, 0][sat_mask]
            hist, _ = np.histogram(hues, bins=[0, 12, 25, 38, 80, 102, 130, 160, 181])
            labels = ["red", "orange", "yellow", "green", "cyan", "blue", "purple", "pink"]
            top_idx = int(np.argmax(hist))
            if hist[top_idx] > 0:
                colors.append(labels[top_idx])
        if not colors:
            colors.append("neutral")
        return colors[:2]

    def _extract_opencv_features(self, image_file: Path) -> Tuple[List[float], Dict[str, Any]]:
        img = cv2.imread(str(image_file))
        if img is None:
            # Fallback read via PIL if cv2 imread hits unicode path issues
            pil_img = Image.open(image_file).convert("RGB")
            img = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)

        height, width = img.shape[:2]
        resized = cv2.resize(img, (224, 224), interpolation=cv2.INTER_AREA)

        # 1. Global + 2x2 Spatial HSV Histograms
        hsv = cv2.cvtColor(resized, cv2.COLOR_BGR2HSV)
        hist_parts: List[np.ndarray] = []
        global_hist = cv2.calcHist([hsv], [0, 1], None, [12, 4], [0, 180, 0, 256]).flatten()
        hist_parts.append(self._l2_normalize(global_hist.astype(np.float32)))

        for r in range(2):
            for c in range(2):
                patch = hsv[r * 112 : (r + 1) * 112, c * 112 : (c + 1) * 112]
                ph = cv2.calcHist([patch], [0, 1], None, [8, 3], [0, 180, 0, 256]).flatten()
                hist_parts.append(self._l2_normalize(ph.astype(np.float32)))

        # 2. Structural Edge & Gradient Orientation Descriptor
        gray = cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY)
        edges = cv2.Canny(gray, 80, 180)
        edge_density = float(np.mean(edges > 0))
        gx = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)
        gy = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)
        mag, ang = cv2.cartToPolar(gx, gy, angleInDegrees=True)
        ori_hist, _ = np.histogram(ang, bins=16, range=(0, 360), weights=mag)
        ori_vec = self._l2_normalize(ori_hist.astype(np.float32))

        # 3. Low-res 8x8 grayscale luminance signature
        tiny = cv2.resize(gray, (8, 8), interpolation=cv2.INTER_AREA).flatten().astype(np.float32) / 255.0
        tiny_vec = self._l2_normalize(tiny - float(np.mean(tiny)))

        combined = self._l2_normalize(np.concatenate(hist_parts + [ori_vec, tiny_vec]))

        # ORB keypoints count as complexity metric
        orb = cv2.ORB_create(nfeatures=200)
        keypoints = orb.detect(gray, None)

        metadata = {
            "width": int(width),
            "height": int(height),
            "aspect_ratio": round(width / max(height, 1), 2),
            "dominant_colors": self._dominant_color_name(resized),
            "edge_density": round(edge_density, 4),
            "orb_keypoints": len(keypoints),
            "model_used": "Fallback: OpenCV HSV + Spatial Edge Descriptor",
            "embedding_dim": len(combined),
        }
        return [round(float(x), 6) for x in combined], metadata

    def extract(self, image_path: Optional[str]) -> Tuple[Optional[List[float]], Optional[Dict[str, Any]]]:
        """Extract visual embedding and OpenCV structural metadata for an uploaded image."""
        resolved = resolve_upload_path(image_path)
        if not resolved:
            return None, None

        cv_embedding, metadata = self._extract_opencv_features(resolved)

        if self._try_load_clip() and self._clip_model is not None and self._clip_processor is not None:
            try:
                import torch  # type: ignore

                pil_img = Image.open(resolved).convert("RGB")
                inputs = self._clip_processor(images=pil_img, return_tensors="pt")
                with torch.no_grad():
                    image_features = self._clip_model.get_image_features(**inputs)
                    # Handle both tensor and BaseModelOutputWithPooling across transformers versions
                    if not isinstance(image_features, torch.Tensor):
                        image_features = getattr(image_features, "pooler_output", image_features[0])
                    vec = image_features[0].cpu().numpy().astype(np.float32)
                    vec = self._l2_normalize(vec)
                metadata["model_used"] = f"CLIP ({self.CLIP_MODEL_ID})"
                metadata["embedding_dim"] = int(len(vec))
                return [round(float(x), 6) for x in vec], metadata
            except Exception:
                # Keep OpenCV fallback cleanly labelled if CLIP inference fails
                pass

        return cv_embedding, metadata

    @staticmethod
    def cosine_similarity(vec_a: Optional[List[float]], vec_b: Optional[List[float]]) -> float:
        if not vec_a or not vec_b or len(vec_a) != len(vec_b):
            return 0.0
        a = np.asarray(vec_a, dtype=np.float32)
        b = np.asarray(vec_b, dtype=np.float32)
        denom = float(np.linalg.norm(a) * np.linalg.norm(b))
        if denom < 1e-12:
            return 0.0
        sim = float(np.dot(a, b) / denom)
        # CLIP / histogram cosine similarities can sit in [0.15..1.0]; clamp cleanly to [0, 1]
        return round(max(0.0, min(1.0, sim)), 4)

    def compare(
        self,
        lost_emb: Optional[List[float]],
        lost_meta: Optional[Dict[str, Any]],
        found_emb: Optional[List[float]],
        found_meta: Optional[Dict[str, Any]],
        lost_image_path: Optional[str] = None,
        found_image_path: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Compare two items visually, handling missing images or dimension mismatches safely."""
        if not lost_emb or not found_emb:
            return {
                "score": 0.0,
                "has_both_images": False,
                "model_used": self.active_model_label,
                "shared_colors": [],
                "reason": "One or both reports do not include a photograph.",
            }

        # Re-extract if embeddings came from different model dimensions
        if len(lost_emb) != len(found_emb):
            if lost_image_path and found_image_path:
                new_a, meta_a = self.extract(lost_image_path)
                new_b, meta_b = self.extract(found_image_path)
                if new_a and new_b and len(new_a) == len(new_b):
                    lost_emb, lost_meta = new_a, meta_a
                    found_emb, found_meta = new_b, meta_b

        raw_cos = self.cosine_similarity(lost_emb, found_emb)
        # Rescale CLIP cosine similarity softly when CLIP is used (CLIP pairs typically span 0.65..0.97)
        model_used = (lost_meta or {}).get("model_used") or self.active_model_label
        if "CLIP" in model_used:
            # Map [0.65, 0.97] -> [0.0, 1.0] smoothly so visually distinct items separate cleanly
            calibrated = max(0.0, min(1.0, (raw_cos - 0.65) / 0.32))
        else:
            calibrated = raw_cos

        colors_a = set((lost_meta or {}).get("dominant_colors", []))
        colors_b = set((found_meta or {}).get("dominant_colors", []))
        shared_colors = sorted(colors_a & colors_b)

        # Gentle color bonus if dominant OpenCV colors agree
        if shared_colors and calibrated < 0.95:
            calibrated = min(1.0, calibrated + 0.05)

        return {
            "score": round(float(calibrated), 4),
            "raw_cosine": raw_cos,
            "has_both_images": True,
            "model_used": model_used,
            "shared_colors": shared_colors,
            "reason": (
                f"Visual similarity {round(calibrated * 100, 1)}% via {model_used}"
                + (f" (matching palette: {', '.join(shared_colors)})" if shared_colors else "")
            ),
        }


image_agent = ImageIntelligenceAgent()
