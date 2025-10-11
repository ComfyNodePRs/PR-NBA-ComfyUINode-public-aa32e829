"""
LoadImageInput Node
Load images from the input folder with subfolder support
"""

import os
import hashlib
import numpy as np
import torch
from PIL import Image, ImageOps, ImageSequence
import folder_paths
import node_helpers
import re

class LoadImageInput:
    """
    Load images from the input folder with subfolder support.
    Similar to LoadImageOutput but for input folder and supports subfolders.
    """

    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "image": ("COMBO", {
                    "image_upload": True,
                    "image_folder": "input",
                    "remote": {
                        "route": "/internal/files/input",
                        "refresh_button": True,
                        "control_after_refresh": "first",
                    },
                }),
            }
        }

    DESCRIPTION = "Load an image from the input folder with subfolder support. When the refresh button is clicked, the node will update the image list and automatically select the first image, allowing for easy iteration."
    EXPERIMENTAL = True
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

    def load_image(self, image):
        """
        Load an image from the input folder
        """
        image_path = folder_paths.get_annotated_filepath(image)
        
        # Load the image using PIL
        img = node_helpers.pillow(Image.open, image_path)
        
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
            raise ValueError(f"No valid images found in {image_path}")
        
        # Clean the image name for output
        cleaned_img_name = self.clean_image_name(image)
        
        # Return the first image and mask, along with the cleaned image name
        return (output_images[0], output_masks[0], cleaned_img_name)

    @classmethod
    def IS_CHANGED(s, image):
        """
        Check if the node should be re-executed
        """
        image_path = folder_paths.get_annotated_filepath(image)
        m = hashlib.sha256()
        with open(image_path, 'rb') as f:
            m.update(f.read())
        return m.digest().hex()

    @classmethod
    def VALIDATE_INPUTS(s, image):
        """
        Validate inputs
        """
        if not image:
            return "Image selection is required"
        
        image_path = folder_paths.get_annotated_filepath(image)
        if not os.path.exists(image_path):
            return f"Image file does not exist: {image_path}"
        
        return True 