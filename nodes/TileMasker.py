import torch
import numpy as np
from PIL import Image
import cv2

def ceildiv(big, small):
    """Correct ceiling division that avoids floating-point errors"""
    return -(big // -small)

class BBox:
    """Grid bbox matching TiledDiffusion's BBox class"""
    def __init__(self, x: int, y: int, w: int, h: int):
        self.x = x
        self.y = y
        self.w = w
        self.h = h
        self.box = [x, y, x + w, y + h]
        self.slicer = slice(None), slice(None), slice(y, y + h), slice(x, x + w)

def split_bboxes(w: int, h: int, tile_w: int, tile_h: int, overlap_w: int = 16, overlap_h: int = 16, init_weight: float = 1.0):
    """
    Split image into tiled bboxes with separate width and height overlaps
    Enhanced version supporting independent horizontal and vertical overlap control
    Returns list of BBox objects and weight tensor showing overlap accumulation
    """
    cols = ceildiv((w - overlap_w), (tile_w - overlap_w))
    rows = ceildiv((h - overlap_h), (tile_h - overlap_h))
    dx = (w - tile_w) / (cols - 1) if cols > 1 else 0
    dy = (h - tile_h) / (rows - 1) if rows > 1 else 0

    bbox_list = []
    weight = torch.zeros((1, 1, h, w), dtype=torch.float32)
    
    for row in range(rows):
        y = min(int(row * dy), h - tile_h)
        for col in range(cols):
            x = min(int(col * dx), w - tile_w)
            
            bbox = BBox(x, y, tile_w, tile_h)
            bbox_list.append(bbox)
            weight[bbox.slicer] += init_weight

    return bbox_list, weight

# Backward compatibility function for single overlap
def split_bboxes_single_overlap(w: int, h: int, tile_w: int, tile_h: int, overlap: int = 16, init_weight: float = 1.0):
    """Backward compatibility wrapper for single overlap parameter"""
    return split_bboxes(w, h, tile_w, tile_h, overlap, overlap, init_weight)

class TileMasker:
    """
    Creates a tiled grid mask using TiledDiffusion's exact tile calculation logic.
    Shows overlap regions in white (1.0) and non-overlapped regions in black (0.0).
    Uses weight accumulation to identify overlapping areas precisely.
    """
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image": ("IMAGE",),
                "tile_width": ("INT", {"default": 512, "min": 64, "max": 2048, "step": 8}),
                "tile_height": ("INT", {"default": 512, "min": 64, "max": 2048, "step": 8}),
                "tile_overlap_width": ("INT", {"default": 64, "min": 0, "max": 256, "step": 8}),
                "tile_overlap_height": ("INT", {"default": 64, "min": 0, "max": 256, "step": 8}),
                "expand_width": ("INT", {"default": 0, "min": -100, "max": 100, "step": 1}),
                "expand_height": ("INT", {"default": 0, "min": -100, "max": 100, "step": 1}),
                "blur_radius": ("INT", {"default": 0, "min": 0, "max": 50, "step": 1}),
            }
        }
    
    RETURN_TYPES = ("MASK",)
    RETURN_NAMES = ("tile_mask",)
    FUNCTION = "create_tile_mask"
    CATEGORY = "NBA/mask"
    
    def create_tile_mask(self, image, tile_width, tile_height, tile_overlap_width, tile_overlap_height, expand_width, expand_height, blur_radius):
        """
        Create a tiled grid mask using TiledDiffusion's logic with separate width/height overlaps.
        Uses weight accumulation to identify overlapping areas precisely.
        
        Args:
            image: Input image tensor (B, H, W, C)
            tile_width: Width of each tile in pixels
            tile_height: Height of each tile in pixels
            tile_overlap_width: Horizontal overlap between tiles in pixels
            tile_overlap_height: Vertical overlap between tiles in pixels
            expand_width: Expand/contract the horizontal overlap (can be negative)
            expand_height: Expand/contract the vertical overlap (can be negative)
            blur_radius: Blur radius for the mask edges (0 = no blur)
            
        Returns:
            mask: Tensor mask where overlapped areas are white (1.0) and non-overlapped are black (0.0)
        """
        
        # Get image dimensions from the first image in batch
        batch_size, height, width, channels = image.shape
        
        # Create masks for each batch
        masks = torch.zeros((batch_size, height, width), dtype=torch.float32)
        
        # Apply expand parameters to modify effective overlap sizes
        # Expand can increase (positive) or decrease (negative) the overlap regions
        effective_overlap_width = tile_overlap_width + expand_width
        effective_overlap_height = tile_overlap_height + expand_height
        
        # Constrain overlaps to reasonable bounds
        effective_overlap_width = max(0, min(effective_overlap_width, tile_width - 4))
        effective_overlap_height = max(0, min(effective_overlap_height, tile_height - 4))
        
        # Process each batch item
        for b in range(batch_size):
            # Use enhanced split_bboxes function with separate width and height overlaps
            bbox_list, weight_tensor = split_bboxes(width, height, tile_width, tile_height, 
                                                  effective_overlap_width, effective_overlap_height, 1.0)
            
            # Extract the 2D weight matrix for this image
            weights = weight_tensor[0, 0]  # Remove batch and channel dimensions
            
            # Create binary mask: white (1.0) for overlapped areas, black (0.0) for non-overlapped
            # Areas with weight > 1.0 are considered overlapped (have multiple tile coverage)
            batch_mask = (weights > 1.0).float()
            
            # Apply blur if specified
            if blur_radius > 0:
                # Convert to numpy for OpenCV blur
                mask_np = batch_mask.numpy()
                kernel_size = blur_radius * 2 + 1
                blurred_mask = cv2.GaussianBlur(mask_np, (kernel_size, kernel_size), 0)
                batch_mask = torch.from_numpy(blurred_mask).float()
            
            # Ensure values are in [0, 1] range
            batch_mask = torch.clamp(batch_mask, 0, 1)
            
            # Store in the batch mask
            masks[b] = batch_mask
            
            # Debug info (only for first batch item)
            if b == 0:
                num_tiles = len(bbox_list)
                max_weight = torch.max(weights)
                overlap_pixels = torch.sum(weights > 1.0).item()
                total_pixels = width * height
                overlap_percentage = (overlap_pixels / total_pixels) * 100
                
                print(f"TileMasker - Using TiledDiffusion logic with separate overlaps:")
                print(f"  Image: {width}×{height}, Tiles: {tile_width}×{tile_height}")
                print(f"  Base overlaps: {tile_overlap_width}×{tile_overlap_height}px")
                print(f"  Expand: {expand_width}×{expand_height}px")
                print(f"  Effective overlaps: {effective_overlap_width}×{effective_overlap_height}px")
                print(f"  Generated {num_tiles} tiles, Max weight: {max_weight:.1f}")
                print(f"  Overlap area: {overlap_percentage:.1f}% of image")
                
                # Print tile positions for debugging
                for i, bbox in enumerate(bbox_list[:6]):  # Show first 6 tiles only
                    print(f"    Tile {i}: ({bbox.x},{bbox.y}) to ({bbox.x+bbox.w},{bbox.y+bbox.h})")
                if len(bbox_list) > 6:
                    print(f"    ... and {len(bbox_list)-6} more tiles")
        
        return (masks,)

    def validate_mask_generation(self):
        """Test mask generation with separate overlap controls to ensure it works correctly."""
        # Create a dummy 512x512 image tensor
        test_image = torch.zeros((1, 512, 512, 3), dtype=torch.float32)
        
        # Test scenario 1: Single tile (no overlap should be all black)
        mask1 = self.create_tile_mask(test_image, 512, 512, 0, 0, 0, 0, 0)[0]
        assert mask1.shape == (1, 512, 512), f"Expected mask shape (1, 512, 512), got {mask1.shape}"
        assert torch.min(mask1) >= 0.0 and torch.max(mask1) <= 1.0, "Mask values should be in [0,1] range"
        assert torch.sum(mask1) == 0, "Single tile with no overlap should be all black"
        
        # Test scenario 2: Multiple tiles with equal overlaps
        mask2 = self.create_tile_mask(test_image, 256, 256, 32, 32, 0, 0, 0)[0]
        assert mask2.shape == (1, 512, 512), f"Expected mask shape (1, 512, 512), got {mask2.shape}"
        assert torch.sum(mask2) > 0, "Multiple tiles with overlap should have white regions"
        equal_overlap_pixels = torch.sum(mask2).item()
        
        # Test scenario 3: Different width/height overlaps
        mask3 = self.create_tile_mask(test_image, 256, 256, 64, 16, 0, 0, 0)[0]  # More horizontal overlap
        different_overlap_pixels = torch.sum(mask3).item()
        assert different_overlap_pixels != equal_overlap_pixels, "Different overlaps should produce different results"
        
        # Test scenario 4: Test expand parameters independently
        mask4 = self.create_tile_mask(test_image, 256, 256, 32, 32, 16, 0, 0)[0]  # expand width only
        mask5 = self.create_tile_mask(test_image, 256, 256, 32, 32, 0, 16, 0)[0]  # expand height only
        width_expanded_pixels = torch.sum(mask4).item()
        height_expanded_pixels = torch.sum(mask5).item()
        
        assert width_expanded_pixels > equal_overlap_pixels, "Width expand should increase overlap area"
        assert height_expanded_pixels > equal_overlap_pixels, "Height expand should increase overlap area"
        
        print("✓ TileMasker validation passed - Separate overlap controls working correctly")
        print(f"  Single tile (no overlap): {torch.sum(mask1).item()} white pixels")
        print(f"  Equal overlaps (32×32px): {equal_overlap_pixels} white pixels")
        print(f"  Different overlaps (64×16px): {different_overlap_pixels} white pixels") 
        print(f"  Width expanded (+16×0): {width_expanded_pixels} white pixels")
        print(f"  Height expanded (0×+16): {height_expanded_pixels} white pixels")
        return True
