"""
Enhanced Load Image From Folder Node
Based on ComfyUI's LoadImageOutput but allows custom folder path specification
"""

import os
import hashlib
import numpy as np
import torch
from PIL import Image, ImageOps, ImageSequence
import folder_paths
import node_helpers

class LoadImageFromFolder:
    """
    Load images from a custom folder path.
    Allows you to specify any local folder path instead of being fixed to output folder.
    """

    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "folder_path": ("STRING", {
                    "default": "", 
                    "multiline": False,
                    "tooltip": "Local folder path to load images from (e.g., C:/Users/username/Pictures)"
                }),
                "image": ("COMBO", {
                    "image_upload": True,
                    "tooltip": "Select an image from the specified folder"
                }),
            },
            "optional": {
                "refresh": ("BOOLEAN", {
                    "default": False,
                    "tooltip": "Toggle to refresh the image list from the folder"
                }),
            }
        }

    CATEGORY = "NBA/Image/Loaders"
    RETURN_TYPES = ("IMAGE", "MASK")
    RETURN_NAMES = ("image", "mask")
    FUNCTION = "load_image"
    DESCRIPTION = "Load images from a custom folder path. Specify your local folder path to browse and load images from any directory."

    def load_image(self, folder_path, image, refresh=False):
        """
        Load an image from the specified folder path
        """
        if not folder_path:
            raise ValueError("Folder path cannot be empty. Please specify a valid folder path.")
        
        if not os.path.exists(folder_path):
            raise ValueError(f"Folder path does not exist: {folder_path}")
        
        if not os.path.isdir(folder_path):
            raise ValueError(f"Path is not a directory: {folder_path}")
        
        # Construct full image path
        image_path = os.path.join(folder_path, image)
        
        if not os.path.exists(image_path):
            raise ValueError(f"Image file does not exist: {image_path}")
        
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
                mask = torch.zeros((64, 64), dtype=torch.float32, device="cpu")
                
            output_images.append(image_tensor)
            output_masks.append(mask.unsqueeze(0))
        
        if len(output_images) > 1 and img.format not in excluded_formats:
            output_image = torch.cat(output_images, dim=0)
            output_mask = torch.cat(output_masks, dim=0)
        else:
            output_image = output_images[0]
            output_mask = output_masks[0]
        
        return (output_image, output_mask)

    @classmethod
    def IS_CHANGED(s, folder_path, image, refresh=False):
        """
        Check if the image file has changed
        """
        if not folder_path or not image:
            return ""
        
        image_path = os.path.join(folder_path, image)
        if not os.path.exists(image_path):
            return ""
        
        m = hashlib.sha256()
        with open(image_path, 'rb') as f:
            m.update(f.read())
        return m.digest().hex()

    @classmethod
    def VALIDATE_INPUTS(s, folder_path, image, refresh=False):
        """
        Validate the inputs
        """
        if not folder_path:
            return "Folder path cannot be empty"
        
        if not os.path.exists(folder_path):
            return f"Folder path does not exist: {folder_path}"
        
        if not os.path.isdir(folder_path):
            return f"Path is not a directory: {folder_path}"
        
        if image:
            image_path = os.path.join(folder_path, image)
            if not os.path.exists(image_path):
                return f"Image file does not exist: {image_path}"
        
        return True

    @classmethod
    def get_image_list(cls, folder_path):
        """
        Get list of image files from the specified folder
        """
        if not folder_path or not os.path.exists(folder_path):
            return []
        
        try:
            files = [f for f in os.listdir(folder_path) if os.path.isfile(os.path.join(folder_path, f))]
            # Filter for common image formats
            image_extensions = {'.png', '.jpg', '.jpeg', '.bmp', '.tiff', '.tif', '.webp', '.gif'}
            image_files = [f for f in files if any(f.lower().endswith(ext) for ext in image_extensions)]
            return sorted(image_files)
        except Exception as e:
            print(f"Error reading folder {folder_path}: {e}")
            return []


class LoadImageFromFolderAdvanced(LoadImageFromFolder):
    """
    Advanced version with additional options
    """
    
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "folder_path": ("STRING", {
                    "default": "", 
                    "multiline": False,
                    "tooltip": "Local folder path to load images from"
                }),
                "image": ("COMBO", {
                    "image_upload": True,
                    "tooltip": "Select an image from the specified folder"
                }),
            },
            "optional": {
                "refresh": ("BOOLEAN", {
                    "default": False,
                    "tooltip": "Toggle to refresh the image list from the folder"
                }),
                "recursive": ("BOOLEAN", {
                    "default": False,
                    "tooltip": "Search subfolders recursively"
                }),
                "file_pattern": ("STRING", {
                    "default": "*",
                    "tooltip": "File pattern to filter images (e.g., *.jpg, IMG_*, etc.)"
                }),
            }
        }

    DESCRIPTION = "Advanced version of LoadImageFromFolder with recursive search and file pattern filtering."

    @classmethod
    def get_image_list(cls, folder_path, recursive=False, file_pattern="*"):
        """
        Get list of image files with advanced filtering
        """
        if not folder_path or not os.path.exists(folder_path):
            return []
        
        try:
            import fnmatch
            
            image_files = []
            image_extensions = {'.png', '.jpg', '.jpeg', '.bmp', '.tiff', '.tif', '.webp', '.gif'}
            
            if recursive:
                for root, dirs, files in os.walk(folder_path):
                    for file in files:
                        if any(file.lower().endswith(ext) for ext in image_extensions):
                            if fnmatch.fnmatch(file, file_pattern):
                                # Get relative path from the base folder
                                rel_path = os.path.relpath(os.path.join(root, file), folder_path)
                                image_files.append(rel_path)
            else:
                files = [f for f in os.listdir(folder_path) if os.path.isfile(os.path.join(folder_path, f))]
                image_files = [f for f in files 
                              if any(f.lower().endswith(ext) for ext in image_extensions) 
                              and fnmatch.fnmatch(f, file_pattern)]
            
            return sorted(image_files)
        except Exception as e:
            print(f"Error reading folder {folder_path}: {e}")
            return []

# Node mapping for ComfyUI
# NODE_CLASS_MAPPINGS = {
#     "LoadImageFromFolder": LoadImageFromFolder,
#     "LoadImageFromFolderAdvanced": LoadImageFromFolderAdvanced
# }

# NODE_DISPLAY_NAME_MAPPINGS = {
#     "LoadImageFromFolder": "NBA Load Image From Folder",
#     "LoadImageFromFolderAdvanced": "NBA Load Image From Folder (Advanced)"
# } 