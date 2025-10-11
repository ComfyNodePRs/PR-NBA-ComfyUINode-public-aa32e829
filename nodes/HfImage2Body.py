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

class HfImage2BodyNode:
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "input_image": ("IMAGE",),  # Input image
                "caption_type": (['Descriptive', 'Descriptive (Informal)', 'Training Prompt', 'MidJourney', 
                                  'Booru tag list', 'Booru-like tag list', 'Art Critic', 
                                  'Product Listing', 'Social Media Post'], {"default": "Descriptive"}),
                "caption_length": (['any', 'very short', 'short', 'medium-length', 'long', 'very long', 
                                    '20', '30', '40', '50', '60', '70', '80', '90', '100', 
                                    '110', '120', '130', '140', '150', '160', '170', '180', 
                                    '190', '200', '210', '220', '230', '240', '250', '260'], 
                                   {"default": "long"}),
                "extra_options": (['If there is a person/character in the image you must refer to them as {name}.',
                                   'Do NOT include information about people/characters that cannot be changed (like ethnicity, gender, etc), but do still include changeable attributes (like hair style).',
                                   'Include information about lighting.',
                                   'Include information about camera angle.',
                                   'Include information about whether there is a watermark or not.',
                                   'Include information about whether there are JPEG artifacts or not.',
                                   'If it is a photo you MUST include information about what camera was likely used and details such as aperture, shutter speed, ISO, etc.',
                                   'Do NOT include anything sexual; keep it PG.',
                                   'Do NOT mention the image\'s resolution.',
                                   'You MUST include information about the subjective aesthetic quality of the image from low to very high.',
                                   'Include information on the image\'s composition style, such as leading lines, rule of thirds, or symmetry.',
                                   'Do NOT mention any text that is in the image.',
                                   'Specify the depth of field and whether the background is in focus or blurred.',
                                   'If applicable, mention the likely use of artificial or natural lighting sources.',
                                   'Do NOT use any ambiguous language.',
                                   'Include whether the image is sfw, suggestive, or nsfw.',
                                   'ONLY describe the most important elements of the image.'], 
                                  {"default": []}),
                "name_input": ("STRING", {"default": "Hello!!", "multiline": False}),  # Person/Character Name
                "custom_prompt": ("STRING", {"default": "Hello!!", "multiline": True}),  # Custom Prompt
                "hf_token": ("STRING", {"default": "hf_dummy_token_replace_with_real_token", "multiline": False}),
            }
        }

    CATEGORY = "NBA/HuggingFace"
    RETURN_TYPES = ("STRING", "STRING")  # Returns prompt and caption
    RETURN_NAMES = ("prompt_used", "caption")
    FUNCTION = "execute"

    def execute(self, input_image, caption_type, caption_length, extra_options, name_input, custom_prompt, hf_token):
        try:
            # Create temp directory
            temp_dir = folder_paths.get_temp_directory()
            os.makedirs(temp_dir, exist_ok=True)
            
            # Convert tensor to PIL image
            pil_image = tensor2pil(input_image)
            
            # Save image
            input_path = os.path.join(temp_dir, f"joy_caption_{os.urandom(4).hex()}.jpg")
            pil_image.save(input_path, format="JPEG")
            
            if not os.path.exists(input_path):
                raise FileNotFoundError(f"Failed to save image at {input_path}")
            
            # Initialize client and make prediction
            client = Client("fancyfeast/joy-caption-alpha-two", hf_token=hf_token)
            result = client.predict(
                input_image=handle_file(input_path),
                caption_type=caption_type,
                caption_length=caption_length,
                extra_options=extra_options,
                name_input=name_input,
                custom_prompt=custom_prompt,
                api_name="/stream_chat"
            )
            
            # Cleanup
            if os.path.exists(input_path):
                os.remove(input_path)
                
            return result  # Returns prompt and caption
            
        except Exception as e:
            print(f"Error in JoyCaption: {str(e)}")
            raise e