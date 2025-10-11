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
            "Tensor must have shape [H, W, C] or [1, H, W, C] with C = 3 (RGB).")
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
        # If the option is "None", return empty list
        if options.lower() == "none":
            return []
        return [options] if options else []
    elif isinstance(options, list):
        # Filter out "None" values and empty strings
        return [opt for opt in options if opt and opt.lower() != "none"]
    return []

class HfJoyCaptionV2Node:
    """
    JoyCaption V2 Node using the Beta-One model with improved generation parameters.
    Supports advanced caption generation with temperature, top_p, and token control.
    """
    
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "input_image": ("IMAGE",),  # Input image
                "caption_type": (['Descriptive', 'Descriptive (Casual)', 'Straightforward', 'Stable Diffusion Prompt', 
                                  'MidJourney', 'Danbooru tag list', 'e621 tag list', 'Rule34 tag list', 
                                  'Booru-like tag list', 'Art Critic', 'Product Listing', 'Social Media Post'], 
                                 {"default": "Descriptive"}),
                "caption_length": (['any', 'very short', 'short', 'medium-length', 'long', 'very long', 
                                    'Twitter post (140 characters)', 'Instagram caption', 
                                    '20', '30', '40', '50', '60', '70', '80', '90', '100', 
                                    '110', '120', '130', '140', '150', '160', '170', '180', 
                                    '190', '200', '250', '300', '400', '500'], 
                                   {"default": "long"}),
                "extra_options": (['None',
                                   'If there is a person/character in the image you must refer to them as {name}.',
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
                                   'If it is a work of art, do not include the artist\'s name or the title of the work.',
                                   'Identify the image orientation (portrait, landscape, or square) and aspect ratio if obvious.',
                                   'Use vulgar slang and profanity, such as (but not limited to) "fucking," "slut," "cock," etc.',
                                   'Do NOT use polite euphemisms—lean into blunt, casual phrasing.',
                                   'Include information about the ages of any people/characters when applicable.',
                                   'Mention whether the image depicts an extreme close-up, close-up, medium close-up, medium shot, cowboy shot, medium wide shot, wide shot, or extreme wide shot.',
                                   'Do not mention the mood/feeling/etc of the image.',
                                   'Explicitly specify the vantage height (eye-level, low-angle worm\'s-eye, bird\'s-eye, drone, rooftop, etc.).',
                                   'If there is a watermark, you must mention it.',
                                   'Your response will be used by a text-to-image model, so avoid useless meta phrases like "This image shows…", "You are looking at...", etc.'], 
                                  {"default": "None"}),  # Default to None to clear extra options
                "name_input": ("STRING", {"default": "", "multiline": False}),  # Person/Character Name
                "custom_prompt": ("STRING", {"default": "", "multiline": True}),  # Custom Prompt
                "hf_token": ("STRING", {"default": "", "multiline": False}),
            },
            "optional": {
                "temperature": ("FLOAT", {"default": 0.6, "min": 0.1, "max": 2.0, "step": 0.1}),
                "top_p": ("FLOAT", {"default": 0.9, "min": 0.1, "max": 1.0, "step": 0.05}),
                "max_new_tokens": ("INT", {"default": 512, "min": 50, "max": 1024, "step": 50}),
                "log_prompt": ("BOOLEAN", {"default": True}),
                "max_retries": ("INT", {"default": 3, "min": 1, "max": 10, "step": 1}),
                "timeout": ("INT", {"default": 60, "min": 30, "max": 300, "step": 10}),
                "enable_debug": ("BOOLEAN", {"default": False}),
            }
        }

    CATEGORY = "NBA/HuggingFace"
    RETURN_TYPES = ("STRING", "STRING", "STRING", "STRING")  
    RETURN_NAMES = ("caption", "prompt_used", "generation_params", "status")
    FUNCTION = "execute"

    def execute(self, input_image, caption_type, caption_length, extra_options, 
                name_input, custom_prompt, hf_token, 
                temperature=0.6, top_p=0.9, max_new_tokens=512, log_prompt=True,
                max_retries=3, timeout=60, enable_debug=False):
        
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
            
            # Create generation parameters info
            gen_params = {
                "temperature": temperature,
                "top_p": top_p,
                "max_new_tokens": max_new_tokens,
                "log_prompt": log_prompt,
                "model": "fancyfeast/joy-caption-beta-one",
                "endpoint": "/chat_joycaption"
            }
            gen_params_str = json.dumps(gen_params, indent=2)
            
            if enable_debug:
                print(f"[DEBUG] Caption type: {caption_type}")
                print(f"[DEBUG] Caption length: {caption_length}")
                print(f"[DEBUG] Extra options count: {len(extra_options)}")
                print(f"[DEBUG] Generation params: {gen_params_str}")
            
            # Create temp directory
            temp_dir = folder_paths.get_temp_directory()
            os.makedirs(temp_dir, exist_ok=True)
            
            # Convert tensor to PIL image
            pil_image = tensor2pil(input_image)
            
            # Save image with better naming
            input_path = os.path.join(temp_dir, f"joy_caption_v2_{os.urandom(8).hex()}.jpg")
            pil_image.save(input_path, format="JPEG", quality=95)
            
            if not os.path.exists(input_path):
                raise FileNotFoundError(f"Failed to save image at {input_path}")
            
            if enable_debug:
                print(f"[DEBUG] Image saved: {input_path}")
                print(f"[DEBUG] Image size: {pil_image.size}")
            
            # Initialize client with the beta-one space
            client = Client("fancyfeast/joy-caption-beta-one", hf_token=hf_token)
            
            # Retry logic
            last_error = None
            result = None
            
            for attempt in range(max_retries):
                try:
                    if enable_debug:
                        print(f"[DEBUG] Attempt {attempt + 1}/{max_retries}")
                    
                    # Build the prompt first if we have extra options or specific requirements
                    if extra_options or name_input:
                        # Use build_prompt to create the proper prompt
                        prompt_result = client.predict(
                            caption_type=caption_type,
                            caption_length=caption_length,
                            extra_options=extra_options,
                            name_input=name_input,
                            api_name="/build_prompt"
                        )
                        # Use the built prompt, or fallback to custom prompt
                        final_prompt = prompt_result if prompt_result else (custom_prompt if custom_prompt else "Write a detailed description for this image.")
                    else:
                        final_prompt = custom_prompt if custom_prompt else "Write a detailed description for this image."
                    
                    # Use the main chat endpoint with the proper prompt
                    result = client.predict(
                        input_image=handle_file(input_path),
                        prompt=final_prompt,
                        temperature=temperature,
                        top_p=top_p,
                        max_new_tokens=max_new_tokens,
                        log_prompt=log_prompt,
                        api_name="/chat_joycaption"
                    )
                    
                    # Success - break out of retry loop
                    break
                    
                except Exception as e:
                    last_error = e
                    if enable_debug:
                        print(f"[DEBUG] Attempt {attempt + 1} failed: {str(e)}")
                    
                    # Try fallback with simpler prompt if primary fails
                    if attempt == 0:
                        try:
                            if enable_debug:
                                print("[DEBUG] Trying fallback with simple prompt...")
                            
                            # Fallback to simple prompt without build_prompt
                            simple_prompt = custom_prompt if custom_prompt else f"Write a {caption_length} {caption_type.lower()} description for this image."
                            result = client.predict(
                                input_image=handle_file(input_path),
                                prompt=simple_prompt,
                                temperature=temperature,
                                top_p=top_p,
                                max_new_tokens=max_new_tokens,
                                log_prompt=log_prompt,
                                api_name="/chat_joycaption"
                            )
                            final_prompt = simple_prompt  # Update prompt_used for output
                            break
                            
                        except Exception as fallback_error:
                            if enable_debug:
                                print(f"[DEBUG] Fallback also failed: {str(fallback_error)}")
                            last_error = fallback_error
                    
                    if attempt < max_retries - 1:
                        continue
                    else:
                        raise last_error
            
            # Handle the result properly - /chat_joycaption returns a single string
            caption = ""
            prompt_used = final_prompt if 'final_prompt' in locals() else f"Caption Type: {caption_type}, Length: {caption_length}"
            
            if isinstance(result, str):
                caption = sanitize_text(result)
            elif isinstance(result, (list, tuple)) and len(result) > 0:
                caption = sanitize_text(str(result[0]))
            elif isinstance(result, dict):
                caption = sanitize_text(str(result.get('caption', result.get('output', str(result)))))
            else:
                caption = sanitize_text(str(result))
            
            # Validate output
            if not caption:
                raise ValueError("No caption generated. Please try again with different parameters.")
            
            status_msg = f"Success! Generated {len(caption)} characters using Beta-One model"
            
            if enable_debug:
                print(f"[DEBUG] Prompt length: {len(prompt_used)}")
                print(f"[DEBUG] Caption length: {len(caption)}")
                print(f"[DEBUG] Status: {status_msg}")
                
            return (caption, prompt_used, gen_params_str, status_msg)
            
        except Exception as e:
            error_msg = f"Error: {str(e)}"
            print(f"Error in JoyCaptionV2: {error_msg}")
            
            # Return empty strings with error status
            return ("", "", json.dumps(gen_params, indent=2) if 'gen_params' in locals() else "", error_msg)
            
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
