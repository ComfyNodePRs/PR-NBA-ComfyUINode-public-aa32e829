from typing import List, Tuple
import torch
import numpy as np
from PIL import Image


# Target area anchored near 1MP (1024*1024), aligned with kontext-style behavior
TARGET_AREA = 1024 * 1024  # 1_048_576
MIN_SIZE_DEFAULT = 512
MAX_SIZE_DEFAULT = 2048
STEP_DEFAULT = 32

# Base curated ~1MP resolutions (multiples of 32), symmetric around 1024x1024.
# Kept to preserve legacy behavior/preferences when aspect ties occur.
_BASE_CURATED_RESOLUTIONS: List[Tuple[int, int]] = [
    # Around 1MP, multiples of 32; symmetric around 1024x1024
    (512, 2048), (2048, 512),
    (576, 1792), (1792, 576),
    (640, 1632), (1632, 640),
    (704, 1472), (1472, 704),
    (736, 1408), (1408, 736),
    (768, 1344), (1344, 768),
    (832, 1248), (1248, 832),
    (896, 1152), (1152, 896),
    (960, 1088), (1088, 960),
    (992, 1056), (1056, 992),
    (1024, 1024),
]


# Preferred resolutions: curated only, to match expected mappings precisely
PREFERRED_NANOBANANA_RESOLUTIONS: List[Tuple[int, int]] = list(_BASE_CURATED_RESOLUTIONS)


def _generate_grid(min_size: int, max_size: int, step: int) -> List[Tuple[int, int]]:
    """Generate all (w, h) multiples of `step` within [min_size, max_size].

    This can be used as a fallback when curated sizes do not cover
    a particular aspect ratio well, but is disabled by default to
    preserve exact mappings for known cases.
    """
    if min_size > max_size:
        raise ValueError("min_size must be <= max_size")
    # Align to step grid
    def _align_down(v: int) -> int:
        return (v // step) * step
    def _align_up(v: int) -> int:
        return ((v + step - 1) // step) * step
    lo = max(step, _align_up(min_size))
    hi = _align_down(max_size)
    res: List[Tuple[int, int]] = []
    for w in range(lo, hi + 1, step):
        for h in range(lo, hi + 1, step):
            res.append((w, h))
    return res


def choose_nanobanana_size(
    width: int,
    height: int,
    *,
    aspect_weight: float = 2.0,
    min_size: int = MIN_SIZE_DEFAULT,
    max_size: int = MAX_SIZE_DEFAULT,
    use_fallback_grid: bool = False,
    step: int = STEP_DEFAULT,
    target_area: int = TARGET_AREA,
) -> Tuple[int, int]:
    """Return the target (w, h) chosen by closest aspect ratio
    from the preferred kontext-like resolution set above.

    This reproduces mappings like:
      - 1536x2816 -> 736x1408
      - 2025x1350 -> 1248x832
      - 2048x2048 -> 1024x1024
      - 512x672   -> 896x1152
      - 704x672   -> 1056x992
      - 960x914   -> 1056x992
    """
    if height <= 0:
        raise ValueError("height must be positive")
    aspect = width / height
    # Build candidate set constrained to [min_size, max_size]
    curated = [
        wh for wh in PREFERRED_NANOBANANA_RESOLUTIONS
        if min_size <= wh[0] <= max_size and min_size <= wh[1] <= max_size
    ]
    candidates: List[Tuple[int, int]] = list(curated)
    if use_fallback_grid:
        grid = _generate_grid(min_size=min_size, max_size=max_size, step=step)
        base_set = set(curated)
        candidates.extend([wh for wh in grid if wh not in base_set])
    # Score by a weighted sum of relative aspect error and relative area error.
    # This prevents extreme sizes with minuscule aspect error but huge area drift.
    def _score(wh: Tuple[int, int]) -> float:
        w, h = wh
        cand_aspect = w / h
        cand_area = w * h
        aspect_err = abs(cand_aspect - aspect) / aspect
        area_err = abs(cand_area - target_area) / target_area
        return aspect_weight * aspect_err + area_err

    best_w, best_h = min(candidates, key=_score)
    return best_w, best_h


# Utility functions for tensor/pil conversion (borrowed from ResizeByPixelRatio)
def tensor2pil(tensor: torch.Tensor) -> Image.Image:
    if tensor.ndim == 4:
        tensor = tensor.squeeze(0)
    if tensor.ndim == 3 and tensor.shape[-1] in [3, 4]:
        np_image = (tensor.cpu().numpy() * 255).astype(np.uint8)
    else:
        raise ValueError("Tensor shape must be [1, H, W, C] or [H, W, C] with C = 3 or 4.")
    pil_image = Image.fromarray(np_image, "RGBA" if tensor.shape[-1] == 4 else "RGB")
    return pil_image

def pil2tensor(image: Image.Image) -> torch.Tensor:
    image = image.convert("RGB")
    np_image = np.array(image).astype(np.float32) / 255.0
    tensor = torch.from_numpy(np_image).unsqueeze(0)
    return tensor

# ComfyUI node implementing the scaling using the above rule
class NanoBananaImageScale:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image": ("IMAGE",),
                "resize_approach": (["resize", "crop", "stretch"], {"default": "stretch"}),
            },
            "hidden": {
                "unique_id": "UNIQUE_ID",
            },
        }

    RETURN_TYPES = ("IMAGE", "INT", "INT", "STRING")
    RETURN_NAMES = ("images", "width", "height", "aspect_ratio")
    FUNCTION = "scale"
    CATEGORY = "NBA/LLM"
    DESCRIPTION = (
        "Resize the image to the closest preferred ~1MP, 32-multiple kontext size. "
        "Choose between resize (maintain aspect), crop (center crop to target aspect), "
        "or stretch (ignore aspect ratio). Returns image, width, height, and aspect ratio "
        "with preview display showing dimensions and memory usage."
    )

    def scale(self, image, resize_approach="resize", unique_id=None):
        # Handle batch input
        if isinstance(image, list) or (hasattr(image, 'shape') and image.shape[0] > 1):
            images = image
        else:
            images = [image]
        
        results = []
        target_w, target_h = None, None
        
        for img in images:
            # image tensor layout: [batch, height, width, channels]
            width = int(img.shape[2])
            height = int(img.shape[1])
            
            # Get target dimensions using nanobanana algorithm
            target_w, target_h = choose_nanobanana_size(
                width, height,
                aspect_weight=2.0,
                min_size=MIN_SIZE_DEFAULT,
                max_size=MAX_SIZE_DEFAULT,
                use_fallback_grid=False,
                step=STEP_DEFAULT,
                target_area=TARGET_AREA,
            )
            
            # Convert to PIL for processing
            pil_img = tensor2pil(img)
            
            if resize_approach == "crop":
                # Center crop to match target aspect ratio
                old_aspect = width / height
                new_aspect = target_w / target_h
                
                if old_aspect > new_aspect:
                    # Image is wider than target aspect - crop width
                    crop_w = int(height * new_aspect)
                    x = (width - crop_w) // 2
                    pil_img = pil_img.crop((x, 0, x + crop_w, height))
                elif old_aspect < new_aspect:
                    # Image is taller than target aspect - crop height
                    crop_h = int(width / new_aspect)
                    y = (height - crop_h) // 2
                    pil_img = pil_img.crop((0, y, width, y + crop_h))
                # If aspect ratios are equal, no cropping needed
            
            elif resize_approach == "stretch":
                # Stretch to exact target dimensions (ignore aspect ratio)
                pil_img = pil_img.resize((target_w, target_h), Image.Resampling.LANCZOS)
                results.append(pil2tensor(pil_img))
                continue
            
            # For "resize" approach or after cropping, resize to target dimensions
            pil_img = pil_img.resize((target_w, target_h), Image.Resampling.LANCZOS)
            results.append(pil2tensor(pil_img))
        
        # Combine results into batch tensor
        if len(results) == 1:
            batch_tensor = results[0]
        else:
            batch_tensor = torch.cat(results, dim=0)
        
        # Calculate aspect ratio in common format (like WAS_Image_Aspect_Ratio)
        import math
        gcd = math.gcd(target_w, target_h)
        gcd_w = target_w // gcd
        gcd_h = target_h // gcd
        aspect_ratio_common = f"{gcd_w}:{gcd_h}"
        
        # Display size and dimension information like ImageResizeKJv2
        if unique_id:
            try:
                from server import PromptServer
                num_elements = batch_tensor.numel()
                element_size = batch_tensor.element_size()
                memory_size_mb = (num_elements * element_size) / (1024 * 1024)
                
                PromptServer.instance.send_progress_text(
                    f"<tr><td>Output: </td><td><b>{batch_tensor.shape[0]}</b> x <b>{batch_tensor.shape[2]}</b> x <b>{batch_tensor.shape[1]} | {memory_size_mb:.2f}MB</b></td></tr>",
                    unique_id
                )
            except:
                pass
        
        return batch_tensor, target_w, target_h, aspect_ratio_common

