from nodes import NODE_CLASS_MAPPINGS as ALL_NODE
from gradio_client import Client, handle_file
import torch, os, numpy as np
from PIL import Image, ImageOps
import folder_paths

def i2tensor(i) -> torch.Tensor:
    i = ImageOps.exif_transpose(i)
    image = i.convert("RGBA")  # preserve alpha
    image = np.array(image).astype(np.float32) / 255.0
    image = torch.from_numpy(image)[None,]
    return image 

def tensor2pil(tensor: torch.Tensor) -> Image.Image:
    if tensor.ndim == 4:
        tensor = tensor.squeeze(0)
    if tensor.ndim == 3 and tensor.shape[-1] in [3, 4]:  # RGB or RGBA
        np_image = (tensor.numpy() * 255).astype(np.uint8)
    else:
        raise ValueError("Tensor shape must be [1, H, W, C] or [H, W, C] with C = 3 or 4.")
    pil_image = Image.fromarray(np_image, "RGBA" if tensor.shape[-1] == 4 else "RGB")
    return pil_image

class HfZenCtrlNode:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image": ("IMAGE",),
                "model_name": ([
                    'zen2con_1024_10000', 
                    'zen2con_1440_17000',
                    'zen_sub_sub_1024_10000',
                    'zen_toys_1024_4000',
                    'zen_toys_1024_15000'  # Corrected
                ], {"default": "zen2con_1024_10000"}),
                "prompt": ("STRING", {"default": "A vibrant background with dynamic lighting and textures", "multiline": True}),
                "steps": ("FLOAT", {"default": 12.0, "min": 1.0, "max": 50.0, "step": 1.0}),
                "s_sub": ("FLOAT", {"default": 1.2, "min": 0.1, "max": 5.0, "step": 0.1}),
                "s_spat": ("FLOAT", {"default": 1.2, "min": 0.1, "max": 5.0, "step": 0.1}),
                "size": ("FLOAT", {"default": 1024.0, "min": 256.0, "max": 2048.0, "step": 64.0}),
                "hf_token": ("STRING", {"default": "hf_dummy_token_replace_with_real_token", "multiline": False}),
            }
        }

    CATEGORY = "NBA/HuggingFace"
    RETURN_TYPES = ("IMAGE",)
    RETURN_NAMES = ("image",)
    FUNCTION = "execute"

    def execute(self, image, model_name, prompt, steps, s_sub, s_spat, size, hf_token):
        temp_dir = folder_paths.get_temp_directory()
        os.makedirs(temp_dir, exist_ok=True)
        input_path = os.path.join(temp_dir, "zen_input.png")

        pil_image = tensor2pil(image).convert("RGB")  # Convert to RGB
        pil_image.save(input_path, format="PNG")
        
        if not os.path.exists(input_path):
            raise FileNotFoundError(f"Image file not found at {input_path}")

        try:
            client = Client("fotographerai/ZenCtrl", hf_token=hf_token)
            result = client.predict(
                image=handle_file(input_path),
                model_name=model_name,
                prompt=prompt,
                steps=steps,
                s_sub=s_sub,
                s_spat=s_spat,
                size=size,
                api_name="/_run"
            )
        except Exception as e:
            print(f"API call failed: {str(e)}")
            raise

        if not isinstance(result, dict) or "url" not in result:
            raise ValueError(f"Unexpected API result format: {result}")
        
        img_url = result["url"]
        img = ALL_NODE["LoadImageUrlNode"]().execute(img_url)["result"][0]
        return (img,)