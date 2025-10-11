from nodes import NODE_CLASS_MAPPINGS as ALL_NODE
import torch, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps
import platform, math, folder_paths, os, subprocess, tempfile
from gradio_client import Client, handle_file
import re
import json
from typing import Optional, Tuple, List, Union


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

def validate_hf_token(token: str) -> bool:
    """Validate Hugging Face token format"""
    if not token or not isinstance(token, str):
        return False
    # Basic HF token validation (starts with hf_ and has reasonable length)
    return token.startswith('hf_') and len(token) > 10

def sanitize_text(text: str) -> str:
    """Clean and sanitize text output"""
    if not text:
        return ""
    # Remove extra whitespace and normalize
    text = ' '.join(text.split())
    # Remove any control characters
    text = re.sub(r'[\x00-\x1f\x7f-\x9f]', '', text)
    return text.strip()

def format_extra_options(options: Union[str, List[str]]) -> List[str]:
    """Ensure extra_options is always a list"""
    if isinstance(options, str):
        return [options] if options else []
    elif isinstance(options, list):
        return [opt for opt in options if opt]
    return []

class HfJoyCaptionAlphaTwoNode:
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "input_image": ("IMAGE",),  # Input image
                "caption_type": (['Descriptive', 'Descriptive (Informal)', 'Training Prompt', 'MidJourney', 
                                  'Booru tag list', 'Booru-like tag list', 'Art Critic', 
                                  'Product Listing', 'Social Media Post', 'Wan2.1 Video', 'Hunyuan Video', 
                                  'Video Cinematic', 'Video Documentary'], {"default": "Descriptive"}),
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
                                   'ONLY describe the most important elements of the image.',
                                   '--- VIDEO GENERATION OPTIONS ---',
                                   'Include camera movement descriptions (pan, tilt, pull-back, dolly, tracking, crash zoom, roll).',
                                   'Describe lighting style for video (soft light, hard light, backlighting, volumetric light).',
                                   'Include composition and perspective details (close-up, wide shot, low angle, high angle, over-the-shoulder, dutch angle).',
                                   'Add temporal effects if applicable (slow motion, timelapse).',
                                   'Structure as: Subject + Scene + Action for video prompts.',
                                   'Include camera language and cinematic techniques.',
                                   'Describe atmosphere and mood for video generation.',
                                   'Add lens type specifications (fisheye, wide-angle, telephoto).',
                                   'Include transition descriptions between scenes.',
                                   'Focus on motion and dynamic elements for video.'], 
                                  {"default": ['Include information about lighting.']}),
                "name_input": ("STRING", {"default": "", "multiline": False}),  # Person/Character Name
                "custom_prompt": ("STRING", {"default": "", "multiline": True}),  # Custom Prompt
                "hf_token": ("STRING", {"default": "", "multiline": False}),
            },
            "optional": {
                "extra_prompt_suffix": ("STRING", {"default": "", "multiline": True}),  # Additional text to append
                "max_retries": ("INT", {"default": 3, "min": 1, "max": 10, "step": 1}),
                "timeout": ("INT", {"default": 30, "min": 10, "max": 120, "step": 5}),
                "enable_debug": ("BOOLEAN", {"default": False}),
            }
        }

    CATEGORY = "NBA/HuggingFace"
    RETURN_TYPES = ("STRING", "STRING", "STRING")  # Returns prompt, caption, and status
    RETURN_NAMES = ("prompt_used", "caption", "status")
    FUNCTION = "execute"

    def execute(self, input_image, caption_type, caption_length, extra_options, 
                name_input, custom_prompt, hf_token, extra_prompt_suffix="", max_retries=3, timeout=30, enable_debug=False):
        
        status_msg = "Processing..."
        input_path = None
        
        try:
            # Input validation
            if not validate_hf_token(hf_token):
                raise ValueError("Invalid Hugging Face token. Please provide a valid token starting with 'hf_'")
            
            if input_image is None or input_image.size == 0:
                raise ValueError("No input image provided")
            
            # Format inputs
            extra_options = format_extra_options(extra_options)
            name_input = name_input.strip() if name_input else ""
            custom_prompt = custom_prompt.strip() if custom_prompt else ""
            extra_prompt_suffix = extra_prompt_suffix.strip() if extra_prompt_suffix else ""
            
            if enable_debug:
                print(f"[DEBUG] Caption type: {caption_type}")
                print(f"[DEBUG] Caption length: {caption_length}")
                print(f"[DEBUG] Extra options count: {len(extra_options)}")
                print(f"[DEBUG] Extra suffix: '{extra_prompt_suffix}'")
            
            # Create temp directory
            temp_dir = folder_paths.get_temp_directory()
            os.makedirs(temp_dir, exist_ok=True)
            
            # Convert tensor to PIL image
            pil_image = tensor2pil(input_image)
            
            # Save image with better naming
            input_path = os.path.join(temp_dir, f"joy_caption_{os.urandom(8).hex()}.jpg")
            pil_image.save(input_path, format="JPEG", quality=95)
            
            if not os.path.exists(input_path):
                raise FileNotFoundError(f"Failed to save image at {input_path}")
            
            if enable_debug:
                print(f"[DEBUG] Image saved: {input_path}")
                print(f"[DEBUG] Image size: {pil_image.size}")
            
            # Initialize client with timeout
            client = Client("fancyfeast/joy-caption-alpha-two", hf_token=hf_token)
            
            # Retry logic
            last_error = None
            for attempt in range(max_retries):
                try:
                    if enable_debug:
                        print(f"[DEBUG] Attempt {attempt + 1}/{max_retries}")
                    
                    result = client.predict(
                        input_image=handle_file(input_path),
                        caption_type=caption_type,
                        caption_length=caption_length,
                        extra_options=extra_options,
                        name_input=name_input,
                        custom_prompt=custom_prompt,
                        api_name="/stream_chat"
                    )
                    
                    # Success - break out of retry loop
                    break
                    
                except Exception as e:
                    last_error = e
                    if attempt < max_retries - 1:
                        if enable_debug:
                            print(f"[DEBUG] Attempt {attempt + 1} failed: {str(e)}")
                        continue
                    else:
                        raise last_error
            
            # Handle the result properly to avoid spacing issues
            if isinstance(result, (list, tuple)) and len(result) >= 2:
                prompt_used = sanitize_text(str(result[0])) if result[0] else ""
                caption = sanitize_text(str(result[1])) if result[1] else ""
            elif isinstance(result, dict):
                prompt_used = sanitize_text(str(result.get('prompt', '')))
                caption = sanitize_text(str(result.get('caption', '')))
            else:
                # If result is a single string, use as caption
                result_str = sanitize_text(str(result))
                prompt_used = ""
                caption = result_str
            
            # Validate output
            if not caption:
                raise ValueError("No caption generated. Please try again with different parameters.")
            
            # Add extra prompt suffix if provided
            extra_prompt_suffix = extra_prompt_suffix.strip() if extra_prompt_suffix else ""
            if extra_prompt_suffix:
                # Add separator if caption doesn't end with punctuation
                separator = " " if caption and caption[-1] not in '.!?' else " "
                caption = caption + separator + extra_prompt_suffix
                if enable_debug:
                    print(f"[DEBUG] Added suffix: '{extra_prompt_suffix}'")
            
            status_msg = f"Success! Generated {len(caption)} characters"
            if extra_prompt_suffix:
                status_msg += f" (includes suffix)"
            
            if enable_debug:
                print(f"[DEBUG] Prompt length: {len(prompt_used)}")
                print(f"[DEBUG] Caption length: {len(caption)}")
                print(f"[DEBUG] Status: {status_msg}")
                
            return (prompt_used, caption, status_msg)
            
        except Exception as e:
            error_msg = f"Error: {str(e)}"
            print(f"Error in JoyCaption: {error_msg}")
            
            # Return empty strings with error status
            return ("", "", error_msg)
            
        finally:
            # Always cleanup
            if input_path and os.path.exists(input_path):
                try:
                    os.remove(input_path)
                    if enable_debug:
                        print(f"[DEBUG] Cleaned up: {input_path}")
                except Exception as cleanup_error:
                    if enable_debug:
                        print(f"[DEBUG] Cleanup error: {cleanup_error}")