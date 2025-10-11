"""
LoadImageInputAdvanced Node
Flexible image loading from any folder path with refresh capability
"""

import os
import hashlib
import numpy as np
import torch
from PIL import Image, ImageOps, ImageSequence
import folder_paths
import node_helpers
import fnmatch
import re

class LoadImageInputAdvanced:
    """
    Flexible image loading from any folder path with refresh capability.
    Allows you to specify any local folder path and refresh the image list.
    """

    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "folder_path": ("STRING", {
                    "default": "", 
                    "multiline": False,
                    "tooltip": "Full path to folder containing images (e.g., C:/Users/username/Pictures or leave empty for input folder)"
                }),
                "file_pattern": ("STRING", {
                    "default": "*", 
                    "multiline": False,
                    "tooltip": "File pattern to filter images (e.g., '*.jpg', 'IMG_*', etc.)"
                }),
                "recursive": ("BOOLEAN", {
                    "default": True,
                    "tooltip": "Search subfolders recursively"
                }),
                "image": ("COMBO", {
                    "image_upload": True,
                    "tooltip": "Select an image from the folder (use refresh button to update list)"
                }),
            }
        }

    DESCRIPTION = "Flexible image loading from any folder path with refresh capability, file pattern filtering, and recursive search options."
    CATEGORY = "NBA/Image"
    RETURN_TYPES = ("IMAGE", "MASK", "STRING")
    RETURN_NAMES = ("image", "mask", "img_name")
    FUNCTION = "load_image"

    @staticmethod
    def clean_image_name(image_path):
        """
        Clean image name by removing file extension and replacing special characters with underscores
        """
        # Get the filename without extension
        base_name = os.path.splitext(os.path.basename(image_path))[0]
        
        # Replace special characters with underscores
        # This regex matches any character that is not alphanumeric or underscore
        cleaned_name = re.sub(r'[^a-zA-Z0-9_]', '_', base_name)
        
        # Remove multiple consecutive underscores
        cleaned_name = re.sub(r'_+', '_', cleaned_name)
        
        # Remove leading/trailing underscores
        cleaned_name = cleaned_name.strip('_')
        
        return cleaned_name

    @classmethod
    def get_image_list(cls, folder_path="", file_pattern="*", recursive=True):
        """
        Get list of images based on the specified criteria
        """
        file_list = []
        
        # Determine the base directory to search
        if folder_path:
            # Use custom folder path
            base_dir = folder_path
            if not os.path.exists(base_dir):
                return []
            if not os.path.isdir(base_dir):
                return []
        else:
            # Use ComfyUI input folder
            base_dir = folder_paths.get_input_directory()
        
        # Walk through the directory
        for root, dirs, files in os.walk(base_dir):
            # Skip subdirectories if not recursive
            if not recursive and root != base_dir:
                continue
                
            for file in files:
                # Check if file matches pattern
                if not fnmatch.fnmatch(file.lower(), file_pattern.lower()):
                    continue
                
                # Check if it's an image file
                if any(file.lower().endswith(ext) for ext in ['.png', '.jpg', '.jpeg', '.webp', '.bmp', '.tiff', '.tga']):
                    # Get full path for the file
                    full_path = os.path.join(root, file)
                    # Convert to forward slashes for consistency
                    full_path = full_path.replace("\\", "/")
                    file_list.append(full_path)
        
        return sorted(file_list)

    def load_image(self, folder_path, file_pattern, recursive, image):
        """
        Load an image from the specified folder
        """
        if not image:
            raise ValueError("Image selection is required")
        
        # Check if image path exists
        if not os.path.exists(image):
            raise ValueError(f"Image file does not exist: {image}")
        
        # Load the image using PIL
        img = node_helpers.pillow(Image.open, image)
        
        output_images = []
        output_masks = []
        w, h = None, None
        
        excluded_formats = ['MPO']
        
        for i in ImageSequence.Iterator(img):
            i = node_helpers.pillow(ImageOps.exif_transpose, i)
            
            if i.mode == 'I':
                i = i.point(lambda i: i * (1 / 255))
            image_converted = i.convert("RGB")
            
            if len(output_images) == 0:
                w = image_converted.size[0]
                h = image_converted.size[1]
            
            if image_converted.size[0] != w or image_converted.size[1] != h:
                continue
            
            # Convert to tensor
            image_array = np.array(image_converted).astype(np.float32) / 255.0
            image_tensor = torch.from_numpy(image_array)[None,]
            
            # Handle alpha channel for mask
            if 'A' in i.getbands():
                mask = np.array(i.getchannel('A')).astype(np.float32) / 255.0
                mask = 1. - torch.from_numpy(mask)
            elif i.mode == 'P' and 'transparency' in i.info:
                mask = np.array(i.convert('RGBA').getchannel('A')).astype(np.float32) / 255.0
                mask = 1. - torch.from_numpy(mask)
            else:
                mask = torch.zeros((h, w), dtype=torch.float32, device="cpu")
            
            output_images.append(image_tensor)
            output_masks.append(mask.unsqueeze(0))
        
        if len(output_images) == 0:
            raise ValueError(f"No valid images found in {image}")
        
        # Clean the image name for output
        cleaned_img_name = self.clean_image_name(image)
        
        # Return the first image and mask, along with the cleaned image name
        return (output_images[0], output_masks[0], cleaned_img_name)

    @classmethod
    def IS_CHANGED(s, folder_path, file_pattern, recursive, image):
        """
        Check if the node should be re-executed
        """
        if not image:
            return None
        
        if not os.path.exists(image):
            return None
        
        m = hashlib.sha256()
        with open(image, 'rb') as f:
            m.update(f.read())
        return m.digest().hex()

    @classmethod
    def VALIDATE_INPUTS(s, folder_path, file_pattern, recursive, image):
        """
        Validate inputs
        """
        if not image:
            return "Image selection is required"
        
        if not os.path.exists(image):
            return f"Image file does not exist: {image}"
        
        return True 