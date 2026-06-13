"""
CLIP encoding service – wraps Hugging Face transformers CLIPModel.

Loaded once at application startup and shared across requests via app.state.
"""

import logging
from typing import Optional, Union

import numpy as np
import torch
from PIL import Image
from transformers import CLIPModel, CLIPProcessor

from app.config import settings

logger = logging.getLogger(__name__)


class CLIPService:
    """Singleton service that encodes images and text into 512-d CLIP vectors."""

    _instance: Optional["CLIPService"] = None

    def __new__(cls) -> "CLIPService":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self) -> None:
        if self._initialized:
            return
        self._model: Optional[CLIPModel] = None
        self._processor: Optional[CLIPProcessor] = None
        self._device: str = "cuda" if torch.cuda.is_available() else "cpu"
        self._initialized = True

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def load_model(self) -> None:
        """Download (or load from cache) the CLIP model and processor."""
        logger.info("Loading CLIP model '%s' on device '%s' …", settings.CLIP_MODEL, self._device)
        self._model = CLIPModel.from_pretrained(settings.CLIP_MODEL).to(self._device)
        self._processor = CLIPProcessor.from_pretrained(settings.CLIP_MODEL)
        self._model.eval()
        logger.info("CLIP model loaded successfully.")

    @property
    def is_ready(self) -> bool:
        return self._model is not None and self._processor is not None

    # ------------------------------------------------------------------
    # Encoding helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _normalize(vec: np.ndarray) -> np.ndarray:
        """L2-normalise a vector (or batch of vectors)."""
        norm = np.linalg.norm(vec, axis=-1, keepdims=True)
        norm = np.where(norm == 0, 1, norm)  # avoid div-by-zero
        return (vec / norm).astype(np.float32)

    def _open_image(self, image_input: Union[str, Image.Image]) -> Image.Image:
        """Accept a file-system path or an already-opened PIL Image."""
        if isinstance(image_input, str):
            return Image.open(image_input).convert("RGB")
        if isinstance(image_input, Image.Image):
            return image_input.convert("RGB")
        raise ValueError(f"Unsupported image input type: {type(image_input)}")

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def encode_image(self, image_input: Union[str, Image.Image]) -> np.ndarray:
        """
        Encode a single image into a 512-dimensional L2-normalised float32 vector.

        Parameters
        ----------
        image_input : str | PIL.Image.Image
            A filesystem path or an already-opened PIL image.

        Returns
        -------
        np.ndarray of shape (512,)
        """
        if not self.is_ready:
            raise RuntimeError("CLIP model is not loaded. Call load_model() first.")

        image = self._open_image(image_input)
        inputs = self._processor(images=image, return_tensors="pt").to(self._device)

        with torch.no_grad():
            image_features = self._model.get_image_features(**inputs)

        embedding = image_features.cpu().numpy().flatten()
        return self._normalize(embedding)

    def encode_text(self, text: str) -> np.ndarray:
        """
        Encode a text string into a 512-dimensional L2-normalised float32 vector.

        Parameters
        ----------
        text : str
            The query text.

        Returns
        -------
        np.ndarray of shape (512,)
        """
        if not self.is_ready:
            raise RuntimeError("CLIP model is not loaded. Call load_model() first.")

        inputs = self._processor(text=[text], return_tensors="pt", padding=True, truncation=True).to(self._device)

        with torch.no_grad():
            text_features = self._model.get_text_features(**inputs)

        embedding = text_features.cpu().numpy().flatten()
        return self._normalize(embedding)

    def encode_multimodal(
        self,
        image_input: Union[str, Image.Image],
        text: str,
        image_weight: float = 0.7,
    ) -> np.ndarray:
        """
        Produce a blended embedding from an image and text query.

        The final vector is a weighted sum of the (already L2-normalised)
        image and text embeddings, then re-normalised.

        Parameters
        ----------
        image_input : str | PIL.Image.Image
        text : str
        image_weight : float
            Weight for the image embedding (text gets ``1 - image_weight``).

        Returns
        -------
        np.ndarray of shape (512,)
        """
        image_embedding = self.encode_image(image_input)
        text_embedding = self.encode_text(text)

        text_weight = 1.0 - image_weight
        blended = image_weight * image_embedding + text_weight * text_embedding
        return self._normalize(blended)
