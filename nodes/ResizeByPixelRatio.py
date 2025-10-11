import torch
import numpy as np
from PIL import Image
from comfy_extras.nodes_upscale_model import ImageUpscaleWithModel
import comfy.utils

# Utility functions (from ScaleToPixels)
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

class ResizeByPixelRatio(ImageUpscaleWithModel):
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "img": ("IMAGE",),
                "megapixel": ("FLOAT", {"default": 1.0, "min": 0.1, "max": 100, "step": 0.05}),
                "divisible_by": ("INT", {"default": 64, "min": 1, "max": 512, "step": 1}),
                "keep_proportion": (["resize", "crop", "stretch"], {"default": "resize"}),
            },
            "optional": {
                "upscale_model_opt": ("UPSCALE_MODEL",),
            },
            "hidden": {
                "unique_id": "UNIQUE_ID",
            },
        }

    RETURN_TYPES = ("IMAGE", "INT", "INT", "STRING")
    RETURN_NAMES = ("images", "width", "height", "aspect_ratio")
    CATEGORY = "NBA/Resize"
    FUNCTION = "resize_by_pixel_ratio"

    def resize_by_pixel_ratio(self, img, megapixel, divisible_by, keep_proportion, upscale_model_opt=None, unique_id=None):
        # Assume batch input
        if isinstance(img, list) or (hasattr(img, 'shape') and img.shape[0] > 1):
            images = img
        else:
            images = [img]
        results = []
        out_width, out_height = None, None
        for image in images:
            pil_img = tensor2pil(image)
            width, height = pil_img.size
            aspect_ratio = width / height
            # Calculate target size
            total_pixels = megapixel * 1_000_000
            new_height = int(np.sqrt(total_pixels / aspect_ratio))
            new_width = int(new_height * aspect_ratio)
            # Make divisible
            new_width = (new_width // divisible_by) * divisible_by
            new_height = (new_height // divisible_by) * divisible_by
            if keep_proportion == "crop":
                # Center crop to new aspect
                old_aspect = width / height
                new_aspect = new_width / new_height
                x, y = 0, 0
                crop_img = pil_img
                if old_aspect > new_aspect:
                    crop_w = int(height * new_aspect)
                    x = (width - crop_w) // 2
                    crop_img = pil_img.crop((x, 0, x + crop_w, height))
                elif old_aspect < new_aspect:
                    crop_h = int(width / new_aspect)
                    y = (height - crop_h) // 2
                    crop_img = pil_img.crop((0, y, width, y + crop_h))
                pil_img = crop_img
            elif keep_proportion == "stretch":
                # Ignore aspect ratio
                pass
            # Resize
            if upscale_model_opt is not None:
                # Use upscale model if provided
                upscaled = self.upscale(upscale_model_opt, pil2tensor(pil_img))[0]
                pil_img = tensor2pil(upscaled)
            pil_img = pil_img.resize((new_width, new_height), Image.Resampling.LANCZOS)
            results.append(pil2tensor(pil_img))
            out_width, out_height = new_width, new_height
        batch_tensor = torch.cat(results, dim=0)
        
        # Calculate aspect ratio in common format (like WAS_Image_Aspect_Ratio)
        import math
        gcd = math.gcd(out_width, out_height)
        gcd_w = out_width // gcd
        gcd_h = out_height // gcd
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
        
        return batch_tensor, out_width, out_height, aspect_ratio_common
