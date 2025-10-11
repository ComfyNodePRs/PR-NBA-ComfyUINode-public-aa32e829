import os
from PIL import Image
import torch
import numpy as np

# PIL to Tensor
def pil2tensor(image):
    return torch.from_numpy(np.array(image).astype(np.float32) / 255.0).unsqueeze(0)

class ListImageFilesNode:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "path": ("STRING", {"multiline": True, "placeholder": "Image Directory or File Path"})  # Path to the directory or a single image file
            },
            "optional": {
                "image_load_cap": ("INT", {"default": 0, "min": 0, "step": 1}),  # Limit the number of images loaded
                "start_index": ("INT", {"default": 0, "min": 0, "step": 1}),  # Start loading from this index
                "load_always": ("BOOLEAN", {"default": False, "label_on": "enabled", "label_off": "disabled"}),  # Load images every time function is called, ignoring cache
                "extra_image": ("IMAGE", {"default": None}),  # Optional additional image input
                "keywords_to_exclude": ("STRING", {"default": "", "multiline": True, "placeholder": "Comma-separated keywords to exclude"})  # Keywords to exclude files
            },
            "hidden": {}
        }

    RETURN_TYPES = ("IMAGE", "STRING", "STRING")  # Output will be a tensor or a list of tensors, file names, and the path
    RETURN_NAMES = ("images", "file_names", "path")
    OUTPUT_IS_LIST = (True, True, False)
    FUNCTION = "list_images"
    CATEGORY = "NBA"  # Category in ComfyUI where this node will appear

    def list_images(self, path=None, image_load_cap=0, start_index=0, load_always=False, extra_image=None, keywords_to_exclude=""):
        images = []
        file_names = []

        # Handle optional extra image
        if extra_image is not None:
            extra_image_tensor = pil2tensor(extra_image)  # Convert PIL image to tensor
            images.append(extra_image_tensor)
            file_names.append("extra_image")

        # Proceed only if a path is provided
        if path:
            path = path.strip('"')  # Remove surrounding quotation marks if present
            if os.path.isdir(path):
                # Handle directory path
                valid_extensions = ('.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff', '.tif')
                path = os.path.abspath(path)

                # Convert keywords to a list
                keywords_to_exclude = [kw.strip() for kw in keywords_to_exclude.split(",") if kw.strip()]

                # Load each image, apply transformations, and collect filenames
                file_list = sorted([file for file in os.listdir(path) if file.endswith(valid_extensions) and not any(kw in file for kw in keywords_to_exclude)])
                file_list = file_list[start_index:]  # Apply the start_index offset

                for count, file in enumerate(file_list):
                    if image_load_cap and len(images) >= image_load_cap:
                        break  # Limit the number of images loaded if image_load_cap is set
                    img = Image.open(os.path.join(path, file))
                    img = pil2tensor(img)
                    images.append(img)
                    file_names.append(os.path.splitext(file)[0])  # Get filename without extension

            elif os.path.isfile(path):
                # Handle single image file
                file_name = os.path.basename(path)
                directory = os.path.dirname(path)
                if not any(kw in file_name for kw in keywords_to_exclude):
                    img = Image.open(path)
                    img = pil2tensor(img)
                    images.append(img)
                    file_names.append(os.path.splitext(file_name)[0])
                    return (images, file_names, directory)
                else:
                    raise ValueError("The provided file contains excluded keywords.")

            else:
                raise ValueError("The provided path does not exist or is not accessible.")

        if not path and not images:
            # If no path and no extra image are provided, raise an error
            raise ValueError("No valid path or extra image provided.")

        return (images, file_names, path or "No path provided")
