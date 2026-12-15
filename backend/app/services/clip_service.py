"""
CLIP encoding service – wraps open_clip or HF transformers CLIPModel.

Loaded once at application startup and shared across requests via app.state.
"""

import io
import logging
import os
from typing import Optional, Union

import numpy as np
import requests
import torch
from PIL import Image

from app.config import settings

logger = logging.getLogger(__name__)

# Try to import open_clip and peft
try:
    import open_clip
    from peft import PeftModel
    OPEN_CLIP_AVAILABLE = True
except ImportError:
    OPEN_CLIP_AVAILABLE = False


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
        self._model = None
        self._processor = None
        self._tokenizer = None
        self._device: str = "cuda" if torch.cuda.is_available() else "cpu"
        self._initialized = True

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def load_model(self) -> None:
        """Download (or load from cache) the CLIP model and processor/tokenizer."""
        if settings.USE_OPEN_CLIP:
            if not OPEN_CLIP_AVAILABLE:
                raise ImportError(
                    "open_clip or peft is not installed. Please make sure open-clip-torch and peft are installed."
                )

            logger.info("Loading OpenCLIP model '%s' (pretrained='%s') on device '%s' …",
                        settings.CLIP_MODEL_NAME, settings.CLIP_PRETRAINED_BASE, self._device)

            model, _, preprocess = open_clip.create_model_and_transforms(
                settings.CLIP_MODEL_NAME,
                pretrained=settings.CLIP_PRETRAINED_BASE
            )
            self._tokenizer = open_clip.get_tokenizer(settings.CLIP_MODEL_NAME)

            # Check if custom LoRA directory exists
            lora_dir = settings.CLIP_LORA_DIR
            if lora_dir:
                # We check multiple possible locations (current dir, parent dir, etc.)
                candidates = [
                    lora_dir,
                    os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", lora_dir)),
                    os.path.abspath(os.path.join(os.path.dirname(__file__), "..", lora_dir)),
                ]
                
                found_lora = None
                for candidate in candidates:
                    if os.path.exists(candidate):
                        found_lora = candidate
                        break

                if found_lora:
                    logger.info("Found fine-tuned adapter weights at '%s'. Loading...", found_lora)
                    try:
                        model = PeftModel.from_pretrained(model, found_lora)
                        logger.info("Successfully loaded LoRA adapter weights.")
                    except Exception as e:
                        logger.warning("Could not load LoRA adapter weights (%s). Trying to load state_dict...", e)
                        pt_file = f"{found_lora}.pt"
                        if os.path.exists(pt_file):
                            state_dict = torch.load(pt_file, map_location=self._device, weights_only=True)
                            model.load_state_dict(state_dict)
                            logger.info("Successfully loaded full fine-tuned state_dict weights.")
                else:
                    logger.info("No custom fine-tuned weights found at '%s'. Using base OpenCLIP weights.", lora_dir)

            self._model = model.to(self._device)
            self._processor = preprocess
            self._model.eval()
            logger.info("OpenCLIP model loaded successfully.")
        else:
            # Fallback to Hugging Face transformers
            from transformers import CLIPModel, CLIPProcessor
            logger.info("Loading HF CLIP model '%s' on device '%s' …", settings.CLIP_MODEL, self._device)
            self._model = CLIPModel.from_pretrained(settings.CLIP_MODEL).to(self._device)
            self._processor = CLIPProcessor.from_pretrained(settings.CLIP_MODEL)
            self._model.eval()
            logger.info("HF CLIP model loaded successfully.")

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
        """Accept an http(s) URL, a file-system path or an already-opened PIL Image."""
        if isinstance(image_input, str) and image_input.startswith(("http://", "https://")):
            response = requests.get(image_input, timeout=15)
            response.raise_for_status()
            return Image.open(io.BytesIO(response.content)).convert("RGB")
        if isinstance(image_input, str):
            path_str = image_input
            # Normalize backslashes to forward slashes
            path_str = path_str.replace("\\", "/")
            # Strip leading slash if present for relative local paths
            if path_str.startswith("/uploads/"):
                path_str = path_str[1:]
            elif path_str.startswith("/backend/uploads/"):
                path_str = path_str[9:]  # strip /backend/
            elif path_str.startswith("backend/uploads/"):
                path_str = path_str[8:]  # strip backend/
            return Image.open(path_str).convert("RGB")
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

        if settings.USE_OPEN_CLIP:
            processed = self._processor(image).unsqueeze(0).to(self._device)
            with torch.no_grad():
                image_features = self._model.encode_image(processed)
            embedding = image_features.cpu().numpy().flatten()
        else:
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

        if settings.USE_OPEN_CLIP:
            inputs = self._tokenizer([text]).to(self._device)
            with torch.no_grad():
                text_features = self._model.encode_text(inputs)
            embedding = text_features.cpu().numpy().flatten()
        else:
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

