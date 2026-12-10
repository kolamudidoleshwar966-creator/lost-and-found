import os
import re
from typing import Any, Dict, List, Optional, Set, Tuple

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity as sk_cosine


KNOWN_BRANDS = {
    "apple", "iphone", "macbook", "ipad", "airpods", "samsung", "galaxy", "sony",
    "dell", "hp", "lenovo", "thinkpad", "asus", "acer", "nike", "adidas", "puma",
    "hydroflask", "hydro", "yeti", "stanley", "canon", "nikon", "casio", "timex",
    "ray-ban", "rayban", "jbl", "bose", "logitech", "anker", "fossil", "jansport",
    "northface", "patagonia", "fjallraven", "herschel", "samsonite", "coach",
    "microsoft", "surface", "garmin", "fitbit", "xiaomi", "oneplus", "pixel",
}

KNOWN_COLORS = {
    "black", "white", "silver", "gray", "grey", "blue", "navy", "red", "crimson",
    "maroon", "green", "olive", "yellow", "gold", "rose", "pink", "purple",
    "violet", "brown", "tan", "beige", "orange", "teal", "cyan", "clear",
    "transparent", "matte", "space", "graphite", "midnight", "starlight",
}

KNOWN_ATTRIBUTES = {
    "leather", "metal", "aluminum", "plastic", "fabric", "canvas", "silicone",
    "glass", "wooden", "steel", "stainless", "wireless", "bluetooth", "usb",
    "usbc", "usb-c", "pro", "max", "mini", "air", "plus", "ultra", "cracked",
    "scratched", "sticker", "stickers", "keychain", "lanyard", "zipper",
    "pocket", "case", "cover", "sleeve", "charger", "adapter", "bottle",
    "flask", "wallet", "cardholder", "backpack", "bag", "tote", "laptop",
    "notebook", "phone", "smartphone", "earbuds", "headphones", "keys",
    "key", "id", "card", "umbrella", "glasses", "sunglasses", "watch",
    "smartwatch", "calculator", "textbook", "hoodie", "jacket", "ring",
}

STOPWORDS = {
    "the", "a", "an", "and", "or", "with", "in", "on", "at", "near", "from",
    "to", "of", "for", "is", "was", "it", "my", "has", "have", "had", "very",
    "some", "this", "that", "around", "about", "lost", "found", "item",
}


class DescriptionMatchingAgent:
    """
    NLP Description Matching Agent:
    - Extracts brands, colors, materials/attributes, and salient keywords.
    - Generates semantic embeddings using SentenceTransformers (all-MiniLM-L6-v2) when available.
    - Falls back cleanly to a clearly labelled TF-IDF + Feature Overlap NLP Engine when offline.
    """

    ST_MODEL_ID = "sentence-transformers/all-MiniLM-L6-v2"

    def __init__(self) -> None:
        self._st_model = None
        self._st_attempted = False
        self._st_available = False

    def _try_load_st(self) -> bool:
        if self._st_attempted:
            return self._st_available
        self._st_attempted = True

        if os.environ.get("LFD_DISABLE_SENTENCE_TRANSFORMERS", "").lower() in {"1", "true", "yes"}:
            return False

        try:
            from sentence_transformers import SentenceTransformer  # type: ignore

            allow_download = os.environ.get("LFD_AUTO_DOWNLOAD_MODELS", "false").lower() in {
                "1",
                "true",
                "yes",
            }
            self._st_model = SentenceTransformer(
                self.ST_MODEL_ID, local_files_only=not allow_download
            )
            self._st_available = True
        except Exception:
            self._st_available = False
        return self._st_available

    @property
    def active_model_label(self) -> str:
        if self._try_load_st():
            return f"SentenceTransformers ({self.ST_MODEL_ID})"
        return "Fallback: TF-IDF + Brand/Color/Category NLP Engine"

    @staticmethod
    def tokenize(text: str) -> List[str]:
        cleaned = re.sub(r"[^a-z0-9\-\s]", " ", text.lower())
        tokens = [t.strip("-") for t in cleaned.split() if len(t.strip("-")) >= 2]
        return [t for t in tokens if t not in STOPWORDS]

    def extract_keywords(self, item_name: str, category: str, description: str) -> Dict[str, Any]:
        combined = f"{item_name} {category} {description}"
        tokens = self.tokenize(combined)
        token_set = set(tokens)

        brands = sorted(token_set & KNOWN_BRANDS)
        colors = sorted(token_set & KNOWN_COLORS)
        attributes = sorted(token_set & KNOWN_ATTRIBUTES)

        # Salient general keywords (preserving order, deduplicated)
        salient: List[str] = []
        seen: Set[str] = set()
        for t in tokens:
            if t not in seen and len(t) >= 3:
                seen.add(t)
                salient.append(t)

        return {
            "brands": brands,
            "colors": colors,
            "attributes": attributes,
            "keywords": salient[:15],
            "category": category.lower().strip(),
        }

    def encode_text(self, item_name: str, category: str, description: str) -> Tuple[Optional[List[float]], Dict[str, Any]]:
        keywords = self.extract_keywords(item_name, category, description)
        full_text = f"{item_name}. Category: {category}. {description}"

        if self._try_load_st() and self._st_model is not None:
            try:
                vec = self._st_model.encode(full_text, normalize_embeddings=True)
                keywords["model_used"] = f"SentenceTransformers ({self.ST_MODEL_ID})"
                return [round(float(x), 6) for x in vec], keywords
            except Exception:
                pass

        keywords["model_used"] = "Fallback: TF-IDF + Brand/Color/Category NLP Engine"
        return None, keywords

    @staticmethod
    def _jaccard(a: Set[str], b: Set[str]) -> float:
        if not a or not b:
            return 0.0
        return len(a & b) / len(a | b)

    def compare(
        self,
        lost_name: str,
        lost_category: str,
        lost_desc: str,
        lost_emb: Optional[List[float]],
        lost_kw: Optional[Dict[str, Any]],
        found_name: str,
        found_category: str,
        found_desc: str,
        found_emb: Optional[List[float]],
        found_kw: Optional[Dict[str, Any]],
    ) -> Dict[str, Any]:
        kw_a = lost_kw or self.extract_keywords(lost_name, lost_category, lost_desc)
        kw_b = found_kw or self.extract_keywords(found_name, found_category, found_desc)

        text_a = f"{lost_name} {lost_category} {lost_desc}"
        text_b = f"{found_name} {found_category} {found_desc}"

        model_used = self.active_model_label
        semantic_sim = 0.0

        if lost_emb and found_emb and len(lost_emb) == len(found_emb):
            a = np.asarray(lost_emb, dtype=np.float32)
            b = np.asarray(found_emb, dtype=np.float32)
            denom = float(np.linalg.norm(a) * np.linalg.norm(b))
            if denom > 1e-12:
                semantic_sim = max(0.0, min(1.0, float(np.dot(a, b) / denom)))
                model_used = kw_a.get("model_used") or f"SentenceTransformers ({self.ST_MODEL_ID})"
        else:
            # TF-IDF word + char_wb n-gram cosine similarity
            try:
                vec_word = TfidfVectorizer(ngram_range=(1, 2), stop_words="english")
                mat_w = vec_word.fit_transform([text_a, text_b])
                word_sim = float(sk_cosine(mat_w[0:1], mat_w[1:2])[0][0])
            except Exception:
                word_sim = 0.0

            try:
                vec_char = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5))
                mat_c = vec_char.fit_transform([text_a.lower(), text_b.lower()])
                char_sim = float(sk_cosine(mat_c[0:1], mat_c[1:2])[0][0])
            except Exception:
                char_sim = 0.0

            semantic_sim = 0.65 * word_sim + 0.35 * char_sim
            model_used = "Fallback: TF-IDF + Brand/Color/Category NLP Engine"

        # Structured attribute matching
        brands_a, brands_b = set(kw_a.get("brands", [])), set(kw_b.get("brands", []))
        colors_a, colors_b = set(kw_a.get("colors", [])), set(kw_b.get("colors", []))
        attr_a, attr_b = set(kw_a.get("attributes", [])), set(kw_b.get("attributes", []))
        words_a, words_b = set(kw_a.get("keywords", [])), set(kw_b.get("keywords", []))

        shared_brands = sorted(brands_a & brands_b)
        shared_colors = sorted(colors_a & colors_b)
        shared_attrs = sorted(attr_a & attr_b)
        shared_words = sorted(words_a & words_b)

        category_match = lost_category.lower().strip() == found_category.lower().strip()
        keyword_jaccard = self._jaccard(words_a, words_b)

        # Weighted blend of semantic embedding similarity and structured entity matches
        score = 0.65 * semantic_sim + 0.20 * keyword_jaccard + (0.15 if category_match else 0.0)
        if shared_brands:
            score += 0.08
        if shared_colors:
            score += 0.06
        if shared_attrs:
            score += min(0.08, 0.03 * len(shared_attrs))

        # Penalize explicit brand conflict (e.g. Apple vs Samsung)
        if brands_a and brands_b and not shared_brands:
            score *= 0.65

        score = round(max(0.0, min(1.0, score)), 4)

        return {
            "score": score,
            "semantic_similarity": round(semantic_sim, 4),
            "category_match": category_match,
            "shared_brands": shared_brands,
            "shared_colors": shared_colors,
            "shared_attributes": shared_attrs,
            "shared_keywords": shared_words,
            "model_used": model_used,
            "reason": (
                f"Text similarity {round(score * 100, 1)}% via {model_used}"
                + (f" | Brands: {', '.join(shared_brands)}" if shared_brands else "")
                + (f" | Colors: {', '.join(shared_colors)}" if shared_colors else "")
            ),
        }


nlp_agent = DescriptionMatchingAgent()
