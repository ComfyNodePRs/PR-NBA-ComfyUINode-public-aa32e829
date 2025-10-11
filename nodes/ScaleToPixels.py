import torch
import numpy as np
import comfy.utils
from comfy_extras.nodes_upscale_model import ImageUpscaleWithModel
from PIL import Image

def tensor2pil(tensor: torch.Tensor) -> Image.Image:
    """
    Convert a torch tensor to a PIL Image.
    
    Args:
        tensor: Input tensor with shape [1, H, W, C] or [H, W, C] with C = 3 or 4
        
    Returns:
        PIL Image in RGB or RGBA mode
    """
    if tensor.ndim == 4:
        tensor = tensor.squeeze(0)
    if tensor.ndim == 3 and tensor.shape[-1] in [3, 4]:  # RGB or RGBA
        np_image = (tensor.cpu().numpy() * 255).astype(np.uint8)
    else:
        raise ValueError("Tensor shape must be [1, H, W, C] or [H, W, C] with C = 3 or 4.")
    pil_image = Image.fromarray(np_image, "RGBA" if tensor.shape[-1] == 4 else "RGB")
    return pil_image

def pil2tensor(image: Image.Image) -> torch.Tensor:
    """
    Convert a PIL Image to a torch tensor.
    
    Args:
        image: Input PIL Image
        
    Returns:
        Tensor with shape [1, H, W, C] and values in range [0, 1]
    """
    image = image.convert("RGB")
    np_image = np.array(image).astype(np.float32) / 255.0
    tensor = torch.from_numpy(np_image).unsqueeze(0)
    return tensor

class ScaleToPixels(ImageUpscaleWithModel):
    """
    Scales images to a target total pixel count (megapixels).
    
    This node can both upscale and downscale images to reach the specified megapixel count
    while maintaining aspect ratio. For upscaling, it can optionally use an upscale model
    for better quality when the scale factor is >= 1.2.
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "images": ("IMAGE",),
                "megapixels": ("FLOAT", {"default": 1, "min": 0.1, "max": 100, "step": 0.05}),
            },
            "optional": {
                "upscale_model_opt": ("UPSCALE_MODEL",),
            },
        }

    RETURN_TYPES = ("IMAGE",)
    RETURN_NAMES = ("images",)
    CATEGORY = "NBA/Scale"
    FUNCTION = "ScaleToPixels"

    def image_scale_down(self, images, width, height, crop="center"):
        """
        Scales down images to the specified dimensions with optional cropping.
        
        Args:
            images: Input image tensor with shape (batch, height, width, channels)
            width: Target width
            height: Target height
            crop: Cropping method ("center" or "disabled")
            
        Returns:
            Scaled down images as tensor
        """
        old_width = images.shape[2]
        old_height = images.shape[1]
        
        if crop == "center":
            old_aspect = old_width / old_height
            new_aspect = width / height
            x = 0
            y = 0
            if old_aspect > new_aspect:
                x = round((old_width - old_width * (new_aspect / old_aspect)) / 2)
            elif old_aspect < new_aspect:
                y = round((old_height - old_height * (old_aspect / new_aspect)) / 2)
            s = images[:, y : old_height - y, x : old_width - x, :]
        else:
            s = images

        results = []
        for image in s:
            img = tensor2pil(image).convert("RGB")
            img = img.resize((width, height), Image.Resampling.LANCZOS)
            results.append(pil2tensor(img))

        return (torch.cat(results, dim=0),)

    def image_scale_down_by(self, images, scale_by):
        """
        Scales down images by a factor while maintaining aspect ratio.
        
        Args:
            images: Input image tensor
            scale_by: Scale factor (0 < scale_by <= 1)
            
        Returns:
            Scaled down images as tensor
        """
        width = images.shape[2]
        height = images.shape[1]
        new_width = int(width * scale_by)
        new_height = int(height * scale_by)
        return self.image_scale_down(images, new_width, new_height, "center")

    def image_scale_up_by(self, images: torch.Tensor, scale_by, upscale_model_opt=None):
        """
        Scales up images by a factor while maintaining aspect ratio.
        
        Args:
            images: Input image tensor
            scale_by: Scale factor (scale_by > 1)
            upscale_model_opt: Optional upscale model for better quality
            
        Returns:
            Scaled up images as tensor
        """
        width = round(images.shape[2] * scale_by)
        height = round(images.shape[1] * scale_by)

        # Use upscale model only if scale factor is >= 1.2 and model is provided
        if scale_by < 1.2 or upscale_model_opt is None:
            s = images.movedim(-1, 1)
            s = comfy.utils.common_upscale(s, width, height, "bicubic", "disabled")
            s = s.movedim(1, -1)
            return (s,)
        else:
            s = self.upscale(upscale_model_opt, images)[0]
            return self.image_scale_down(s, width, height, "center")

    def ScaleToPixels(self, images, megapixels, upscale_model_opt=None):
        """
        Scales images to reach the target megapixel count while maintaining aspect ratio.
        
        Args:
            images: Input image tensor with shape (batch, height, width, channels)
            megapixels: Target megapixel count (0.1 to 100)
            upscale_model_opt: Optional upscale model for better quality when upscaling
            
        Returns:
            Scaled images as tensor
        """
        # Validate input
        if megapixels <= 0:
            raise ValueError("Megapixels must be greater than 0")
        
        if images.shape[0] == 0:
            raise ValueError("No images provided")
        
        width = images.shape[2]
        height = images.shape[1]
        
        # Calculate scale factor to reach target megapixels
        target_pixels = megapixels * 1024 * 1024
        current_pixels = width * height
        scale_by = np.sqrt(target_pixels / current_pixels)

        # Scale down if scale factor <= 1, scale up if > 1
        if scale_by <= 1.0:
            return self.image_scale_down_by(images, scale_by)
        else:
            return self.image_scale_up_by(images, scale_by, upscale_model_opt)
