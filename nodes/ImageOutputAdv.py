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
from .ImageOutput import ImageSave, OUTPUT_FILETYPES

class ImageOutputAdv:
    """Advanced image output node with interactive save and workflow control.
    - 'save_trigger' is hidden from the UI, only accessible via JS for the Save button.
    """
    version = '1.0.0'
    last_save_trigger = {}  # Class variable to track per-node state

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
                "save_trigger": ("INT", {"default": 0, "tooltip": "Press the button to save image(s) to output directory."}),
                "mode": (["Always Stop", "Pass Through"], {"default": "Always Stop"}),
            },
            "hidden": {
                "prompt": "PROMPT",
                "extra_pnginfo": "EXTRA_PNGINFO",
                "my_unique_id": "UNIQUE_ID",
                "nbaNodeVersion": ImageOutputAdv.version
            },
        }

    RETURN_TYPES = ("IMAGE",)
    RETURN_NAMES = ("image",)
    FUNCTION = "output"
    CATEGORY = "NBA/image"
    OUTPUT_NODE = True

    def output(self, image, image_output, output_path, save_prefix, prefix_sub, number_padding, file_type, save_trigger, mode, prompt, extra_pnginfo, my_unique_id):
        # Initialize per-node save trigger tracking
        if my_unique_id not in ImageOutputAdv.last_save_trigger:
            ImageOutputAdv.last_save_trigger[my_unique_id] = 0
        last_trigger = ImageOutputAdv.last_save_trigger[my_unique_id]
        save_button_pressed = save_trigger != last_trigger
        if save_button_pressed:
            ImageOutputAdv.last_save_trigger[my_unique_id] = save_trigger

        # Determine output directory and type based on save_trigger and image_output mode
        if save_button_pressed:
            # Save button was pressed - save to output directory
            output_dir = output_path if output_path else folder_paths.get_output_directory()
            node_type = "output"
            actual_image_output = "Save"  # Force save when button pressed
        elif image_output == "Preview":
            # Preview mode - save to temp directory
            output_dir = folder_paths.get_temp_directory()
            node_type = "temp"
            actual_image_output = image_output
            save_prefix = save_prefix + "_preview"
        else:
            # Other modes (Hide, Save, Hide/Save) - use specified output directory
            output_dir = output_path if output_path else folder_paths.get_output_directory()
            node_type = "output"
            actual_image_output = image_output

        # Always use embed_workflow=True, overwrite_existing=False
        nba_save = ImageSave(my_unique_id, prompt, extra_pnginfo, number_padding, False, output_dir)
        results = nba_save.images(image, save_prefix, prefix_sub, actual_image_output, True, file_type)

        # Output logic based on mode
        if mode == "Always Stop":
            # If save button was pressed, allow image to flow downstream
            if save_button_pressed:
                if image_output in ("Hide", "Hide/Save"):
                    return {"ui": {"images": results}, "result": (image,)}
                return {"ui": {"images": results}, "result": (image,)}
            else:
                # Block the image from flowing downstream - return None as the image output
                if image_output in ("Hide", "Hide/Save"):
                    return {"ui": {}, "result": (None,)}
                return {"ui": {"images": results}, "result": (None,)}
        else:  # Pass Through
            # Always pass image downstream
            if image_output in ("Hide", "Hide/Save"):
                if save_button_pressed:
                    return {"ui": {"images": results}, "result": (image,)}
                return (image,)
            return {"ui": {"images": results}, "result": (image,)}

# -------------------
# ImageChecker: Simple preview/pass node (no save)
# -------------------

class ImageChecker:
    """Simplified image preview node with interactive pass button (no save).
    - 'pass_trigger' is hidden from the UI, only accessible via JS for the Pass button.
    """
    version = '1.0.0'
    last_pass_trigger = {}  # Class variable to track per-node state

    def __init__(self):
        pass

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image": ("IMAGE",),
                "pass_trigger": ("INT", {"default": 0, "tooltip": "Press the button to allow image to pass through."}),
            },
            "hidden": {
                "prompt": "PROMPT",
                "extra_pnginfo": "EXTRA_PNGINFO",
                "my_unique_id": "UNIQUE_ID",
                "nbaNodeVersion": ImageChecker.version
            },
        }

    RETURN_TYPES = ("IMAGE",)
    RETURN_NAMES = ("image",)
    FUNCTION = "output"
    CATEGORY = "NBA/image"
    OUTPUT_NODE = True

    def output(self, image, pass_trigger, prompt, extra_pnginfo, my_unique_id):
        # Initialize per-node pass trigger tracking
        if my_unique_id not in ImageChecker.last_pass_trigger:
            ImageChecker.last_pass_trigger[my_unique_id] = 0
        last_trigger = ImageChecker.last_pass_trigger[my_unique_id]
        pass_button_pressed = pass_trigger != last_trigger
        if pass_button_pressed:
            ImageChecker.last_pass_trigger[my_unique_id] = pass_trigger

        # Always preview the image (use temp dir, no save)
        nba_save = ImageSave(my_unique_id, prompt, extra_pnginfo, number_padding=5, overwrite_existing=False, output_dir=folder_paths.get_temp_directory())
        results = nba_save.images(image, filename_prefix="NBA_CheckerPreview", prefix_sub="", output_type="Preview", embed_workflow=True, ext="png")

        # Gate logic: only pass image downstream if button pressed
        if pass_button_pressed:
            return {"ui": {"images": results}, "result": (image,)}
        else:
            return {"ui": {"images": results}, "result": (None,)} 