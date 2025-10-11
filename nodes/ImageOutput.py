import os
import re
import json
import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Union

import numpy as np
import torch
from PIL import Image
from PIL.PngImagePlugin import PngInfo

import folder_paths

OUTPUT_FILETYPES = ["png", "jpg", "jpeg", "tiff", "tif", "webp", "bmp"]

class ImageSave:
    """Enhanced image save class with prefix_sub support"""
    
    def __init__(self, my_unique_id=0, prompt=None, extra_pnginfo=None, number_padding=5, overwrite_existing=False, output_dir=folder_paths.get_temp_directory()):
        self.number_padding = int(number_padding) if number_padding not in [None, "None", 0] else None
        self.overwrite_existing = overwrite_existing
        self.my_unique_id = my_unique_id
        self.prompt = prompt
        self.extra_pnginfo = extra_pnginfo
        self.type = 'temp'
        self.output_dir = output_dir
        if self.output_dir != folder_paths.get_temp_directory():
            self.output_dir = self.folder_parser(self.output_dir, self.prompt, self.my_unique_id)
            if not os.path.exists(self.output_dir):
                self._create_directory(self.output_dir)

    @staticmethod
    def _create_directory(folder: str):
        """Try to create the directory and log the status."""
        print(f"Folder {folder} does not exist. Attempting to create...")
        if not os.path.exists(folder):
            try:
                os.makedirs(folder)
                print(f"{folder} Created Successfully")
            except OSError:
                print(f"Failed to create folder {folder}")
                pass

    @staticmethod
    def _map_filename(filename: str, filename_prefix: str) -> Tuple[int, str, Optional[int]]:
        """Utility function to map filename to its parts."""
        
        # Get the prefix length and extract the prefix
        prefix_len = len(os.path.basename(filename_prefix))
        prefix = filename[:prefix_len]
        
        # Search for the primary digits
        digits = re.search(r'(\d+)', filename[prefix_len:])
        
        # Search for the number in brackets after the primary digits
        group_id = re.search(r'\((\d+)\)', filename[prefix_len:])
        
        return (int(digits.group()) if digits else 0, prefix, int(group_id.group(1)) if group_id else 0)

    @staticmethod
    def _detect_existing_padding(filename: str, number_padding: int) -> Tuple[bool, int, str]:
        """
        Detect if the filename already has padding that matches the number_padding setting.
        Returns: (has_matching_padding, detected_number, base_filename_without_padding)
        """
        if number_padding is None:
            return False, 0, filename
        
        # Pattern to match padding at the end of filename (before extension)
        # This will match patterns like _001, _123, etc. where the number has exactly number_padding digits
        padding_pattern = rf'_(\d{{{number_padding}}})$'
        match = re.search(padding_pattern, filename)
        
        if match:
            detected_number = int(match.group(1))
            # Remove the padding from the filename
            base_filename = re.sub(padding_pattern, '', filename)
            return True, detected_number, base_filename
        
        return False, 0, filename

    @staticmethod
    def _format_date(text: str, date: datetime.datetime) -> str:
        """Format the date according to specific patterns."""
        date_formats = {
            'd': lambda d: d.day,
            'dd': lambda d: '{:02d}'.format(d.day),
            'M': lambda d: d.month,
            'MM': lambda d: '{:02d}'.format(d.month),
            'h': lambda d: d.hour,
            'hh': lambda d: '{:02d}'.format(d.hour),
            'm': lambda d: d.minute,
            'mm': lambda d: '{:02d}'.format(d.minute),
            's': lambda d: d.second,
            'ss': lambda d: '{:02d}'.format(d.second),
            'y': lambda d: d.year,
            'yy': lambda d: str(d.year)[2:],
            'yyy': lambda d: str(d.year)[1:],
            'yyyy': lambda d: d.year,
        }

        # We need to sort the keys in reverse order to ensure we match the longest formats first
        for format_str in sorted(date_formats.keys(), key=len, reverse=True):
            if format_str in text:
                text = text.replace(format_str, str(date_formats[format_str](date)))
        return text

    @staticmethod
    def _gather_all_inputs(prompt: Dict[str, dict], unique_id: str, linkInput: str = '', collected_inputs: Optional[Dict[str, Union[str, List[str]]]] = None) -> Dict[str, Union[str, List[str]]]:
        """Recursively gather all inputs from the prompt dictionary."""
        if prompt == None:
            return {}
        
        collected_inputs = collected_inputs or {}
        prompt_inputs = prompt[str(unique_id)]["inputs"]

        for p_input, p_input_value in prompt_inputs.items():
            a_input = f"{linkInput}>{p_input}" if linkInput else p_input

            if isinstance(p_input_value, list):
                ImageSave._gather_all_inputs(prompt, p_input_value[0], a_input, collected_inputs)
            else:
                existing_value = collected_inputs.get(a_input)
                if existing_value is None:
                    collected_inputs[a_input] = p_input_value
                elif p_input_value not in existing_value:
                    collected_inputs[a_input] = existing_value + "; " + p_input_value

        return collected_inputs
    
    @staticmethod
    def _get_filename_with_padding(output_dir, filename, number_padding, group_id, ext):
        """Return filename with proper padding, intelligently handling existing padding."""
        try:
            # First, check if the filename already has matching padding
            has_matching_padding, existing_number, base_filename = ImageSave._detect_existing_padding(filename, number_padding)
            
            if has_matching_padding:
                # If the filename already has matching padding, use that as the base
                # and find the next available number in the sequence
                filtered = list(filter(lambda a: a[1] == base_filename, 
                                     map(lambda x: ImageSave._map_filename(x, base_filename), os.listdir(output_dir))))
                
                if filtered:
                    # Find the highest number in the sequence
                    max_number = max(f[0] for f in filtered)
                    # Start from the existing number + 1, or max_number + 1, whichever is higher
                    counter = max(existing_number + 1, max_number + 1)
                else:
                    # No existing files with this base name, start from existing number + 1
                    counter = existing_number + 1
                
                # Format with the same padding
                if group_id == 0:
                    return f"{base_filename}_{counter:0{number_padding}}.{ext}"
                else:
                    return f"{base_filename}_{counter:0{number_padding}}_({group_id}).{ext}"
            else:
                # Original logic for files without matching padding
                filtered = list(filter(lambda a: a[1] == filename, 
                                     map(lambda x: ImageSave._map_filename(x, filename), os.listdir(output_dir))))
                last = max(filtered)[0]

                for f in filtered:
                    if f[0] == last:
                        if f[2] == 0 or f[2] == group_id:
                            last += 1
                counter = last
                
                if group_id == 0:
                    return f"{filename}.{ext}" if number_padding is None else f"{filename}_{counter:0{number_padding}}.{ext}"
                else:
                    return f"{filename}_({group_id}).{ext}" if number_padding is None else f"{filename}_{counter:0{number_padding}}_({group_id}).{ext}"
                    
        except (ValueError, FileNotFoundError):
            os.makedirs(output_dir, exist_ok=True)
            
            # Check if the filename already has matching padding
            has_matching_padding, existing_number, base_filename = ImageSave._detect_existing_padding(filename, number_padding)
            
            if has_matching_padding:
                # Start from existing number + 1
                counter = existing_number + 1
                if group_id == 0:
                    return f"{base_filename}_{counter:0{number_padding}}.{ext}"
                else:
                    return f"{base_filename}_{counter:0{number_padding}}_({group_id}).{ext}"
            else:
                # Start from 1
                counter = 1
                if group_id == 0:
                    return f"{filename}.{ext}" if number_padding is None else f"{filename}_{counter:0{number_padding}}.{ext}"
                else:
                    return f"{filename}_({group_id}).{ext}" if number_padding is None else f"{filename}_{counter:0{number_padding}}_({group_id}).{ext}"
    
    @staticmethod
    def filename_parser(output_dir: str, filename_prefix: str, prefix_sub: str, prompt: Dict[str, dict], my_unique_id: str, number_padding: int, group_id: int, ext: str) -> str:
        """Parse the filename using provided patterns and replace them with actual values."""
        # Apply date formatting
        filename = re.sub(r'%date:(.*?)%', lambda m: ImageSave._format_date(m.group(1), datetime.datetime.now()), filename_prefix)
        
        # Add prefix_sub after the main prefix
        if prefix_sub and prefix_sub.strip():
            filename = filename + "_" + prefix_sub.strip()
        
        # Get all inputs from the prompt
        all_inputs = ImageSave._gather_all_inputs(prompt, my_unique_id)

        # Replace input variables in filename
        filename = re.sub(r'%(.*?)%', lambda m: re.sub(r'[^a-zA-Z0-9_\-\. ]', '', str(all_inputs.get(m.group(1), ''))), filename)

        # Handle subfolders
        subfolder = os.path.dirname(os.path.normpath(filename))
        filename = os.path.basename(os.path.normpath(filename))

        output_dir = os.path.join(output_dir, subfolder)
        
        # Clean filename and add padding
        filename = re.sub(r'[^a-zA-Z0-9_\-\. ]', '', filename)[:240-len(ext)]
        filename = ImageSave._get_filename_with_padding(output_dir, filename, number_padding, group_id, ext)

        return filename, subfolder

    @staticmethod
    def folder_parser(output_dir: str, prompt: Dict[str, dict], my_unique_id: str):
        """Parse the output directory with date and input variable replacements."""
        output_dir = re.sub(r'%date:(.*?)%', lambda m: ImageSave._format_date(m.group(1), datetime.datetime.now()), output_dir)
        all_inputs = ImageSave._gather_all_inputs(prompt, my_unique_id)
        
        return re.sub(r'%(.*?)%', lambda m: re.sub(r'[^a-zA-Z0-9_\-\. ]', '', str(all_inputs.get(m.group(1), ''))), output_dir)

    def images(self, images, filename_prefix, prefix_sub, output_type, embed_workflow=True, ext="png", group_id=0):
        """Save images with enhanced prefix support."""
        FORMAT_MAP = {
            "png": "PNG",
            "jpg": "JPEG",
            "jpeg": "JPEG",
            "bmp": "BMP",
            "tif": "TIFF",
            "tiff": "TIFF",
            "webp": "WEBP",
        }

        if ext not in FORMAT_MAP:
            raise ValueError(f"Unsupported file extension {ext}")

        if output_type in ("Hide", "Disabled"):
            return list()
        if output_type in ("Save", "Hide/Save"):
            output_dir = self.output_dir if self.output_dir != folder_paths.get_temp_directory() else folder_paths.get_output_directory()
            self.type = "output"
        if output_type == "Preview":
            output_dir = folder_paths.get_temp_directory()
            filename_prefix = 'NBA_preview'
            ext = "png"

        results = list()
        for image in images:
            img = Image.fromarray(np.clip(255. * image.cpu().numpy(), 0, 255).astype(np.uint8))

            # Replace width and height placeholders
            filename_with_dimensions = filename_prefix.replace("%width%", str(img.size[0])).replace("%height%", str(img.size[1]))

            filename, subfolder = ImageSave.filename_parser(output_dir, filename_with_dimensions, prefix_sub, self.prompt, self.my_unique_id, self.number_padding, group_id, ext)

            file_path = os.path.join(output_dir, subfolder, filename)

            if (embed_workflow in (True, "True")) and (ext in ("png", "webp")):
                if ext == "png":    
                    metadata = PngInfo()
                    if self.prompt is not None:
                        metadata.add_text("prompt", json.dumps(self.prompt))
                        
                    if self.extra_pnginfo is not None:
                        for x in self.extra_pnginfo:
                            metadata.add_text(x, json.dumps(self.extra_pnginfo[x]))
                            
                    if self.overwrite_existing or not os.path.isfile(file_path):
                        img.save(file_path, pnginfo=metadata, format=FORMAT_MAP[ext])
                    else:
                        print(f"File {file_path} already exists... Skipping")
                        
                elif ext == "webp":
                    img_exif = img.getexif()
                    workflow_metadata = ''
                    prompt_str = ''
                    if self.prompt is not None:
                        prompt_str = json.dumps(self.prompt)
                        img_exif[0x010f] = "Prompt:" + prompt_str
                        
                    if self.extra_pnginfo is not None:
                        for x in self.extra_pnginfo:
                            workflow_metadata += json.dumps(self.extra_pnginfo[x])
                            
                    img_exif[0x010e] = "Workflow:" + workflow_metadata
                    exif_data = img_exif.tobytes()

                    if self.overwrite_existing or not os.path.isfile(file_path):
                        img.save(file_path, exif=exif_data, format=FORMAT_MAP[ext])
                    else:
                        print(f"File {file_path} already exists... Skipping")
            else:
                if self.overwrite_existing or not os.path.isfile(file_path):
                    img.save(file_path, format=FORMAT_MAP[ext])
                else:
                    print(f"File {file_path} already exists... Skipping")

            results.append({
                "filename": file_path,
                "subfolder": subfolder,
                "type": self.type
            })

        return results


class ImageOutput:
    """Enhanced image output node with prefix_sub support"""
    
    version = '1.0.0'
    
    def __init__(self):
        pass
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": { 
                "image": ("IMAGE",),
                "image_output": (["Hide", "Preview", "Save", "Hide/Save"], {"default": "Preview"}),
                "output_path": ("STRING", {"default": folder_paths.get_output_directory(), "multiline": False}),
                "save_prefix": ("STRING", {"default": "NBA_ComfyUI"}),
                "prefix_sub": ("STRING", {"default": "", "multiline": False}),
                "number_padding": (["None", 2, 3, 4, 5, 6, 7, 8, 9], {"default": 5}),
                "file_type": (OUTPUT_FILETYPES, {"default": "png"}),
            },
            "hidden": {
                "prompt": "PROMPT", 
                "extra_pnginfo": "EXTRA_PNGINFO", 
                "my_unique_id": "UNIQUE_ID",
                "nbaNodeVersion": ImageOutput.version
            },
        }

    RETURN_TYPES = ("IMAGE",)
    RETURN_NAMES = ("image",)
    FUNCTION = "output"
    CATEGORY = "NBA/image"
    OUTPUT_NODE = True

    def output(self, image, image_output, output_path, save_prefix, prefix_sub, number_padding, file_type, prompt, extra_pnginfo, my_unique_id):
        """Process and save the image with enhanced prefix support"""
        
        nba_save = ImageSave(my_unique_id, prompt, extra_pnginfo, number_padding, False, output_path)
        results = nba_save.images(image, save_prefix, prefix_sub, image_output, True, file_type)

        if image_output in ("Hide", "Hide/Save"):
            return (image,)

        # Output image results to ui and node outputs
        return {"ui": {"images": results}, "result": (image,)}


# Node class mappings for ComfyUI
# NODE_CLASS_MAPPINGS = {
#     "ImageOutput": ImageOutput,
# }

# # Display name mappings for ComfyUI
# NODE_DISPLAY_NAME_MAPPINGS = {
#     "ImageOutput": "NBA Image Output",
# } 