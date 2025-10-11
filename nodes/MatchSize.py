# Common imports for ComfyUI nodes
import torch
import torch.nn.functional as F

# ComfyUI-specific imports  
from nodes import MAX_RESOLUTION
from comfy.utils import common_upscale
from comfy_extras.nodes_upscale_model import ImageUpscaleWithModel
import numpy as np
from PIL import Image

# Import AnyType for flexible type handling
from .FlowAnyChecker import ANY, FlowAnyChecker


class MatchSize:
    """
    Match Size node that resizes images or masks to match the dimensions of another image or mask.
    Takes any image/mask as target input and resizes it to match the dimensions of the target_size input.
    Automatically detects input types and applies appropriate resizing methods.
    """

    @classmethod
    def INPUT_TYPES(cls):
        """
        Defines the input types for the node.
        Uses 'any' type (*) to accept both IMAGE and MASK types automatically.
        """
        return {
            "required": {
                "target": (ANY, {"tooltip": "Image or mask to resize"}),
                "target_size": (ANY, {"tooltip": "Image or mask to get size from"}),
            },
            "optional": {
                "upscale_model_opt": ("UPSCALE_MODEL",),
            }
        }

    # The data types of the outputs of the node.
    RETURN_TYPES = (ANY, "INT", "INT")

    # The names of the outputs of the node.
    RETURN_NAMES = ("result", "width", "height")

    # The name of the function that will be executed when the node is run.
    FUNCTION = "match_size"

    # The category where the node will be placed in the ComfyUI menu.
    CATEGORY = "NBA/image"
    
    @classmethod
    def IS_CHANGED(cls, **kwargs):
        """Force re-execution when inputs change"""
        return float("NaN")

    def match_size(self, target, target_size, upscale_model_opt=None):
        """
        Main execution function that resizes target to match target_size dimensions.
        Uses bicubic interpolation for high quality resizing.
        
        Args:
            target: Image or mask to resize
            target_size: Image or mask to get size from
            
        Returns:
            Tuple of (resized_target, width, height)
        """
        
        # Determine type of target_size and get dimensions
        if len(target_size.shape) == 4:
            # IMAGE type: (batch, height, width, channels)
            _, target_height, target_width, _ = target_size.shape
        elif len(target_size.shape) == 3:
            # MASK type: (batch, height, width)
            _, target_height, target_width = target_size.shape
        else:
            raise ValueError(f"Unsupported target_size shape: {target_size.shape}")
            
        # Get current dimensions
        if len(target.shape) == 4:
            B, H, W, C = target.shape
        elif len(target.shape) == 3:
            B, H, W = target.shape
        else:
            raise ValueError(f"Unsupported target shape: {target.shape}")
            
        # Check if resize is needed
        if H == target_height and W == target_width:
            return (target, target_width, target_height)
            
        # If an upscale model is provided and input is IMAGE, use it before final sizing
        if len(target.shape) == 4 and upscale_model_opt is not None:
            # Helper conversions (NHWC <-> PIL)
            def tensor2pil(tensor):
                if tensor.ndim == 4:
                    tensor = tensor.squeeze(0)
                np_image = (tensor.cpu().numpy() * 255).astype(np.uint8)
                pil_image = Image.fromarray(np_image, "RGBA" if tensor.shape[-1] == 4 else "RGB")
                return pil_image

            def pil2tensor(image: Image.Image):
                image = image.convert("RGB")
                np_image = np.array(image).astype(np.float32) / 255.0
                tensor = torch.from_numpy(np_image).unsqueeze(0)
                return tensor

            upscaler = ImageUpscaleWithModel()
            results = []
            batch = target
            for b in range(batch.shape[0]):
                img_b = batch[b:b+1, ...]  # (1,H,W,C)
                # First upscale with model (factor depends on model), then resize to exact target size
                upscaled_tensor = upscaler.upscale(upscale_model_opt, img_b)[0]
                pil_img = tensor2pil(upscaled_tensor)
                pil_img = pil_img.resize((target_width, target_height), Image.Resampling.LANCZOS)
                results.append(pil2tensor(pil_img))
            result = torch.cat(results, dim=0)
        else:
            # Resize using F.interpolate (works for both images and masks)
            # Convert to (B, C, H, W) format for interpolation
            if len(target.shape) == 4:
                # Image: (B, H, W, C) -> (B, C, H, W)
                target_for_resize = target.permute(0, 3, 1, 2)
            else:
                # Mask: (B, H, W) -> (B, 1, H, W)
                target_for_resize = target.unsqueeze(1)
                
            # Use bicubic for lanczos-like quality (F.interpolate doesn't support lanczos directly)
            mode = "bicubic"
            align_corners = False
                
            # Resize
            resized = F.interpolate(
                target_for_resize,
                size=(target_height, target_width),
                mode=mode,
                align_corners=align_corners
            )
            
            # Convert back to original format
            if len(target.shape) == 4:
                # (B, C, H, W) -> (B, H, W, C)
                result = resized.permute(0, 2, 3, 1)
            else:
                # (B, 1, H, W) -> (B, H, W)
                result = resized.squeeze(1)

        return (result, target_width, target_height)


# Note: The following lines are NOT needed.
# The __init__.py file will automatically discover and register this node.
#
# NODE_CLASS_MAPPINGS = {
#     "MatchSize": MatchSize
# }
# NODE_DISPLAY_NAME_MAPPINGS = {
#     "MatchSize": "NBA Match Size"  
# }
