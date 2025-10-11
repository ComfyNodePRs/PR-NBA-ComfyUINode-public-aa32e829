import torch
import numpy as np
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

class AutoSquareExpand:
    """
    Automatically expands any image to a square by adding padding to the shorter dimension.
    Returns both the expanded square image and a mask indicating the original image area.
    """
    
    version = '1.0.0'
    
    def __init__(self):
        pass
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image": ("IMAGE", {"tooltip": "Input image to expand to square"}),
                "fill_method": (["black", "white", "edge_extend", "mirror"], {
                    "default": "black", 
                    "tooltip": "How to fill the expanded areas"
                }),
                "center_image": ("BOOLEAN", {
                    "default": True, 
                    "tooltip": "Whether to center the original image in the square"
                }),
            }
        }

    RETURN_TYPES = ("IMAGE", "MASK",)
    RETURN_NAMES = ("square_image", "original_mask",)
    FUNCTION = "expand_to_square"
    CATEGORY = "NBA/image"
    
    def expand_to_square(self, image, fill_method, center_image):
        """
        Expand the input image to a square by padding the shorter dimension.
        
        Args:
            image: Input tensor image
            fill_method: How to fill the padded areas
            center_image: Whether to center the original image
            
        Returns:
            Tuple of (expanded_image, mask) where mask shows original image area
        """
        # Convert tensor to PIL for easier manipulation
        pil_image = tensor2pil(image)
        width, height = pil_image.size
        
        # Determine the target size (largest dimension)
        target_size = max(width, height)
        
        # Calculate padding needed
        pad_width = (target_size - width) // 2
        pad_height = (target_size - height) // 2
        
        # Adjust for centering
        if center_image:
            left_pad = pad_width
            right_pad = target_size - width - left_pad
            top_pad = pad_height
            bottom_pad = target_size - height - top_pad
        else:
            # Align to top-left
            left_pad = 0
            right_pad = target_size - width
            top_pad = 0
            bottom_pad = target_size - height
            
        # Create the expanded image based on fill method
        if fill_method == "black":
            # Create black background
            square_image = Image.new("RGB", (target_size, target_size), (0, 0, 0))
            square_image.paste(pil_image, (left_pad, top_pad))
            
        elif fill_method == "white":
            # Create white background
            square_image = Image.new("RGB", (target_size, target_size), (255, 255, 255))
            square_image.paste(pil_image, (left_pad, top_pad))
            
        elif fill_method == "edge_extend":
            # Extend the edge pixels
            square_image = Image.new("RGB", (target_size, target_size))
            
            # Fill with extended edges
            if width < height:
                # Image is tall, extend horizontally
                # Left edge extension
                if left_pad > 0:
                    left_strip = pil_image.crop((0, 0, 1, height))
                    left_fill = left_strip.resize((left_pad, height))
                    square_image.paste(left_fill, (0, top_pad))
                
                # Right edge extension
                if right_pad > 0:
                    right_strip = pil_image.crop((width-1, 0, width, height))
                    right_fill = right_strip.resize((right_pad, height))
                    square_image.paste(right_fill, (left_pad + width, top_pad))
                    
            else:
                # Image is wide, extend vertically
                # Top edge extension
                if top_pad > 0:
                    top_strip = pil_image.crop((0, 0, width, 1))
                    top_fill = top_strip.resize((width, top_pad))
                    square_image.paste(top_fill, (left_pad, 0))
                
                # Bottom edge extension
                if bottom_pad > 0:
                    bottom_strip = pil_image.crop((0, height-1, width, height))
                    bottom_fill = bottom_strip.resize((width, bottom_pad))
                    square_image.paste(bottom_fill, (left_pad, top_pad + height))
                    
            # Paste original image
            square_image.paste(pil_image, (left_pad, top_pad))
            
        elif fill_method == "mirror":
            # Mirror the edges
            square_image = Image.new("RGB", (target_size, target_size))
            
            # This is a simplified mirror - just flip the image
            if width < height:
                # Tall image - mirror horizontally
                if left_pad > 0:
                    # Take a strip from the left side and flip it
                    strip_width = min(left_pad, width)
                    left_strip = pil_image.crop((0, 0, strip_width, height))
                    left_mirror = left_strip.transpose(Image.FLIP_LEFT_RIGHT)
                    square_image.paste(left_mirror, (left_pad - strip_width, top_pad))
                
                if right_pad > 0:
                    # Take a strip from the right side and flip it
                    strip_width = min(right_pad, width)
                    right_strip = pil_image.crop((width - strip_width, 0, width, height))
                    right_mirror = right_strip.transpose(Image.FLIP_LEFT_RIGHT)
                    square_image.paste(right_mirror, (left_pad + width, top_pad))
                    
            else:
                # Wide image - mirror vertically
                if top_pad > 0:
                    strip_height = min(top_pad, height)
                    top_strip = pil_image.crop((0, 0, width, strip_height))
                    top_mirror = top_strip.transpose(Image.FLIP_TOP_BOTTOM)
                    square_image.paste(top_mirror, (left_pad, top_pad - strip_height))
                
                if bottom_pad > 0:
                    strip_height = min(bottom_pad, height)
                    bottom_strip = pil_image.crop((0, height - strip_height, width, height))
                    bottom_mirror = bottom_strip.transpose(Image.FLIP_TOP_BOTTOM)
                    square_image.paste(bottom_mirror, (left_pad, top_pad + height))
                    
            # Paste original image
            square_image.paste(pil_image, (left_pad, top_pad))
        
        # Create mask showing original image area (white = original, black = padded)
        mask = Image.new("L", (target_size, target_size), 0)  # Black background
        white_area = Image.new("L", (width, height), 255)  # White for original area
        mask.paste(white_area, (left_pad, top_pad))
        
        # Convert back to tensors
        square_tensor = pil2tensor(square_image)
        
        # Convert mask to proper format (ComfyUI expects MASK to be a torch tensor)
        mask_array = np.array(mask).astype(np.float32) / 255.0
        mask_tensor = torch.from_numpy(mask_array).unsqueeze(0)
        
        return (square_tensor, mask_tensor)


# Node class mappings for ComfyUI (handled by __init__.py)
# NODE_CLASS_MAPPINGS = {
#     "AutoSquareExpand": AutoSquareExpand,
# }
#
# NODE_DISPLAY_NAME_MAPPINGS = {
#     "AutoSquareExpand": "NBA Auto Square Expand",
# }
