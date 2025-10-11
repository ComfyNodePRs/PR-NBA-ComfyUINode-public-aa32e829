from nodes import NODE_CLASS_MAPPINGS as ALL_NODE
import torch, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps
import platform, math, folder_paths, os, subprocess, tempfile
from gradio_client import Client, handle_file

def i2tensor(i) -> torch.Tensor:
    i = ImageOps.exif_transpose(i)
    image = i.convert("RGB")
    image = np.array(image).astype(np.float32) / 255.0
    image = torch.from_numpy(image)[None,]
    return image 

def tensor2pil(tensor: torch.Tensor) -> Image.Image:
    if tensor.ndim == 4:
        tensor = tensor.squeeze(0)
    if tensor.ndim == 3 and tensor.shape[-1] == 3:
        np_image = (tensor.numpy() * 255).astype(np.uint8)
    else:
        raise ValueError(
            "Tensor phải có shape [H, W, C] hoặc [1, H, W, C] với C = 3 (RGB).")
    pil_image = Image.fromarray(np_image)
    return pil_image        

class HfIcLightV2Node:
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "image": ("IMAGE",),
                "bg_source": (['None', 'Left Light', 'Right Light', 'Top Light', 'Bottom Light'],{"default":"None"}),
                "prompt": ("STRING",{"default":"Hello!!","multiline": True}),
                "n_prompt": ("STRING",{"default":"","multiline": False}),
                "image_size": ("INT", {"default":1024,"min":512,"max":2048}),
                "seed": ("INT", {"default": 0, "min": 0, "max": 0xffffffffffffffff, }),
                "steps": ("INT", {"default":25,"min":1,"max":50}),
                "hf_token": ("STRING", {"default": "hf_dummy_token_replace_with_real_token", "multiline": False}),
            }
        }

    CATEGORY = "NBA/HuggingFace"
    RETURN_TYPES = ("IMAGE",)
    RETURN_NAMES = ("image",)
    FUNCTION = "execute"

    def execute(s, image, bg_source, prompt, n_prompt, image_size, seed, steps, hf_token):
        temp_dir = folder_paths.get_temp_directory()
        if not os.path.isdir(temp_dir):
            os.makedirs(temp_dir)

        samples = image.movedim(-1, 1)
        w = samples.shape[3]
        h = samples.shape[2]
        width = image_size
        height = image_size
        if width / height < w / h:
            height = round(h * width / w)
        else:
            width = round(w * height / h)

        image = tensor2pil(image)
        input_path = os.path.join(temp_dir, "ic_light.jpg")
        image.save(input_path, format="JPEG")

        # Check if the file exists before using it
        if not os.path.exists(input_path):
            raise FileNotFoundError(f"The file {input_path} does not exist.")

        client = Client("lllyasviel/iclight-v2", hf_token=hf_token)
        result = client.predict(
            input_fg=handle_file(input_path),  # Use the saved input_path
            bg_source=bg_source,
            prompt=prompt,
            image_width=width,
            image_height=height,
            num_samples=1,
            seed=seed,
            steps=steps,
            n_prompt=n_prompt,
            cfg=1,
            gs=5,
            rs=1,
            init_denoise=0.999,
            api_name="/process"
        )

        img_path = result[0][0]['image']
        img = ALL_NODE["LoadImageUrlNode"]().execute(img_path)["result"][0]
        return (img,)

class HfIcLightV2VaryNode:
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "image": ("IMAGE",),
                "bg_source": (['None', 'Left Light', 'Right Light', 'Top Light', 'Bottom Light'],{"default":"None"}),
                "prompt": ("STRING",{"default":"Hello!!","multiline": True}),
                "n_prompt": ("STRING",{"default":"lowres, bad anatomy, bad hands, cropped, worst quality","multiline": False}),
                "image_width": ("INT", {"default":1024,"min":512,"max":2048}),
                "image_height": ("INT", {"default":1024,"min":512,"max":2048}),
                "seed": ("INT", {"default": 0, "min": 0, "max": 0xffffffffffffffff, }),
                "steps": ("INT", {"default":25,"min":1,"max":50}),
                "hf_token": ("STRING", {"default": "hf_dummy_token_replace_with_real_token", "multiline": False}),
            }
        }

    CATEGORY = "NBA/HuggingFace"
    RETURN_TYPES = ("IMAGE",)
    RETURN_NAMES = ("image",)
    FUNCTION = "execute"

    def execute(s, image, bg_source, prompt, n_prompt, image_width, image_height, seed, steps, hf_token):
        temp_dir = folder_paths.get_temp_directory()
        if not os.path.isdir(temp_dir):
            os.makedirs(temp_dir)

        samples = image.movedim(-1, 1)
        w = samples.shape[3]
        h = samples.shape[2]
        width = image_width
        height = image_height
        if width / height < w / h:
            height = round(h * width / w)
        else:
            width = round(w * height / h)

        image = tensor2pil(image)
        input_path = os.path.join(temp_dir, "ic_light.jpg")
        image.save(input_path, format="JPEG")

        # Check if the file exists before using it
        if not os.path.exists(input_path):
            raise FileNotFoundError(f"The file {input_path} does not exist.")

        client = Client("lllyasviel/iclight-v2-vary", hf_token=hf_token)
        result = client.predict(
            input_fg=handle_file(input_path),  # Use the saved input_path
            bg_source=bg_source,
            prompt=prompt,
            image_width=width,
            image_height=height,
            num_samples=1,
            seed=seed,
            steps=steps,
            n_prompt=n_prompt,
            cfg=2,
            gs=5,
            enable_hr_fix=True,
            hr_downscale=0.5,
            lowres_denoise=0.8,
            highres_denoise=0.99,
            api_name="/process"
        )

        img_path = result[0][0]['image']
        img = ALL_NODE["LoadImageUrlNode"]().execute(img_path)["result"][0]
        return (img,)

class HfLuminaBrushUniformLitNode:
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "image": ("IMAGE",),
                "prompt": ("STRING",{"default":"Hello!!","multiline": True}),
                "n_prompt": ("STRING",{"default":"","multiline": False}),
                "image_width": ("INT", {"default": 896, "min": 512, "max": 2048}),
                "image_height": ("INT", {"default": 1152, "min": 512, "max": 2048}),
                "seed": ("INT", {"default": 0, "min": 0, "max": 0xffffffffffffffff, }),
                "steps": ("INT", {"default":25,"min":1,"max":50}),
                "hf_token": ("STRING", {"default": "hf_dummy_token_replace_with_real_token", "multiline": False}),
            }
        }

    CATEGORY = "NBA/HuggingFace"
    RETURN_TYPES = ("IMAGE",)
    RETURN_NAMES = ("image",)
    FUNCTION = "execute"

    def execute(s, image, prompt, n_prompt, image_width, image_height, seed, steps, hf_token):
        temp_dir = folder_paths.get_temp_directory()
        if not os.path.isdir(temp_dir):
            os.makedirs(temp_dir)

        image = tensor2pil(image)
        input_path = os.path.join(temp_dir, "ic_light.jpg")
        image.save(input_path, format="JPEG")

        # Check if the file exists before using it
        if not os.path.exists(input_path):
            raise FileNotFoundError(f"The file {input_path} does not exist.")

        client = Client("lllyasviel/lumina_brush_uniform_lit", hf_token=hf_token)
        result = client.predict(
            input_fg=handle_file(input_path),  # Use the saved input_path
            prompt=prompt,
            image_width=image_width,
            image_height=image_height,
            num_samples=1,
            seed=seed,
            steps=steps,
            n_prompt=n_prompt,
            cfg=1,
            gs=5,
            rs=1,
            init_denoise=0.999,
            api_name="/process"
        )

        img_path = result[0][0]['image']
        img = ALL_NODE["LoadImageUrlNode"]().execute(img_path)["result"][0]
        return (img,)

class HfLuminaBrushNode:
    def __init__(self):
        self.client = None

    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "image": ("IMAGE",),
                "scribble_map": ("IMAGE",),
                "prompt": ("STRING", {"default": "Hello!!", "multiline": True}),
                "n_prompt": ("STRING", {"default": "lowres, bad anatomy, bad hands, cropped, worst quality", "multiline": False}),
                "image_width": ("INT", {"default": 896, "min": 512, "max": 2048}),
                "image_height": ("INT", {"default": 1152, "min": 512, "max": 2048}),
                "num_samples": ("INT", {"default": 1, "min": 1, "max": 4}),
                "seed": ("INT", {"default": 12345, "min": 0, "max": 0xffffffffffffffff}),
                "steps": ("INT", {"default": 25, "min": 1, "max": 50}),
                "cfg": ("FLOAT", {"default": 2.0, "min": 1.0, "max": 10.0}),
                "gs": ("INT", {"default": 5, "min": 1, "max": 10}),
                "enable_hr_fix": ("BOOLEAN", {"default": True}),
                "hr_downscale": ("FLOAT", {"default": 0.5, "min": 0.1, "max": 1.0}),
                "lowres_denoise": ("FLOAT", {"default": 0.9, "min": 0.1, "max": 1.0}),
                "highres_denoise": ("FLOAT", {"default": 0.9, "min": 0.1, "max": 1.0}),
                "hf_token": ("STRING", {"default": "", "multiline": False}),
            }
        }
    
    CATEGORY = "NBA/HuggingFace"
    RETURN_TYPES = ("IMAGE",)
    RETURN_NAMES = ("image",)
    FUNCTION = "execute"

    def execute(self, image, scribble_map, prompt, n_prompt, image_width, image_height, 
                num_samples, seed, steps, cfg, gs, enable_hr_fix, hr_downscale, 
                lowres_denoise, highres_denoise, hf_token):

        # Get temp directory for saving intermediate files
        temp_dir = folder_paths.get_temp_directory()
        if not os.path.isdir(temp_dir):
            os.makedirs(temp_dir)

        # Convert input tensor to PIL image and save
        input_image = tensor2pil(image)
        input_path = os.path.join(temp_dir, "lumina_input.png")
        input_image.save(input_path, format="PNG")

        # Convert scribble map tensor to PIL image and save
        scribble_image = tensor2pil(scribble_map)
        scribble_path = os.path.join(temp_dir, "lumina_scribble.png")
        scribble_image.save(scribble_path, format="PNG")

        # Check if files exist
        if not os.path.exists(input_path):
            raise FileNotFoundError(f"The file {input_path} does not exist.")
        if not os.path.exists(scribble_path):
            raise FileNotFoundError(f"The file {scribble_path} does not exist.")

        try:
            # Initialize client if not already initialized
            client = Client("lllyasviel/LuminaBrush", hf_token=hf_token)
            
            # Make prediction
            result = client.predict(
                input_fg=handle_file(input_path),
                scribble_map=handle_file(scribble_path),
                prompt=prompt,
                image_width=image_width,
                image_height=image_height,
                num_samples=num_samples,
                seed=seed,
                steps=steps,
                n_prompt=n_prompt,
                cfg=cfg,
                gs=gs,
                enable_hr_fix=enable_hr_fix,
                hr_downscale=hr_downscale,
                lowres_denoise=lowres_denoise,
                highres_denoise=highres_denoise,
                api_name="/process"
            )

            # Process the result
            if isinstance(result, list) and len(result) > 0:
                img_path = result[0]['image']
                # Use LoadImageUrlNode to load the result image
                img = ALL_NODE["LoadImageUrlNode"]().execute(img_path)["result"][0]
                return (img,)
            else:
                raise ValueError("No valid result returned from API")

        finally:
            # Cleanup temporary files
            if os.path.exists(input_path):
                os.remove(input_path)
            if os.path.exists(scribble_path):
                os.remove(scribble_path)

        return None
