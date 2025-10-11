# OpenRouter LLM Node for ComfyUI
# This node integrates with OpenRouter's API to provide LLM text and image generation capabilitiesp

import json
import requests
import time
import base64
import os
import io
import re
import torch
import random
import hashlib
from PIL import Image, ImageOps
import numpy as np
from typing import Dict, Any, Optional

class OpenRouterLLMNode:
    """
    A ComfyUI node that integrates with OpenRouter's LLM API for text and image generation.
    Supports various models available through OpenRouter with configurable parameters,
    image input/output, dynamic model management, and persistent API key storage.
    """
    
    @classmethod
    def _load_models(cls):
        """Load model list from models.json file"""
        models_file = os.path.join(os.path.dirname(__file__), "models.json")
        try:
            with open(models_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return data.get('models', [])
        except Exception as e:
            print(f"⚠️ Failed to load models.json: {e}")
            # Return default model list
            return [
                "google/gemini-2.5-flash-image-preview:free",
                "google/gemma-3-27b-it:free",
                "qwen/qwen2.5-vl-32b-instruct:free",
                "mistralai/mistral-small-3.2-24b-instruct:free",
                "meta-llama/llama-4-maverick:free",
                "openai/gpt-oss-20b:free",
                "cognitivecomputations/dolphin-mistral-24b-venice-edition:free",
                "moonshotai/kimi-dev-72b:free",
                "qwen/qwen2.5-vl-72b-instruct:free",
                "moonshotai/kimi-k2:free"
            ]
    
    @classmethod
    def _save_models(cls, models_list):
        """Save model list to models.json file"""
        models_file = os.path.join(os.path.dirname(__file__), "models.json")
        try:
            with open(models_file, 'w', encoding='utf-8') as f:
                json.dump({"models": models_list}, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"❌ Failed to save models.json: {e}")

    @classmethod
    def INPUT_TYPES(cls):
        """
        Defines the input types for the OpenRouter LLM node.
        """
        # Load model list from JSON file
        text_models = cls._load_models()
        
        # Add "Add Custom Model..." option at the end
        text_models_with_add = text_models + ["Add Custom Model..."]
        
        return {
            "required": {
                "api_key": ("STRING", {
                    "multiline": False, 
                    "default": "",
                    "placeholder": "Enter your OpenRouter API key"
                }),
                "user_prompt": ("STRING", {
                    "multiline": True, 
                    "default": "Please analyze the provided content."
                }),
                "text_model": (text_models_with_add, {
                    "default": text_models_with_add[0]
                }),
                "seed": ("INT", {
                    "default": -1, 
                    "min": -1, 
                    "max": 0xffffffffffffffff, 
                    "step": 1, 
                    "tooltip": "Random seed control (-1 for random). Note: Image generation models (like Gemini) don't support seed parameter"
                }),
            },
            "optional": {
                "custom_model": ("STRING", {
                    "multiline": False, 
                    "default": "", 
                    "placeholder": "Enter custom model name (use when selecting Add Custom Model...)"
                }),
                "system_prompt": ("STRING", {
                    "multiline": True,
                    "default": "You are a helpful AI assistant."
                }),
                "enable_resize": ("BOOLEAN", {
                    "default": False, 
                    "tooltip": "Enable image size adjustment functionality"
                }),
                "target_width": ("INT", {
                    "default": 1024, 
                    "min": 64, 
                    "max": 2048, 
                    "step": 8, 
                    "tooltip": "Only effective when resize is enabled"
                }),
                "target_height": ("INT", {
                    "default": 1024, 
                    "min": 64, 
                    "max": 2048, 
                    "step": 8, 
                    "tooltip": "Only effective when resize is enabled"
                }),
                "resize_method": (["bicubic", "lanczos", "bilinear", "nearest"], {
                    "default": "lanczos", 
                    "tooltip": "Only effective when resize is enabled"
                }),
                "image_input_1": ("IMAGE",),
                "image_input_2": ("IMAGE",),
                "image_input_3": ("IMAGE",),
            }
        }

    # The data types of the outputs of the node
    RETURN_TYPES = ("IMAGE", "STRING")
    
    # The names of the outputs of the node
    RETURN_NAMES = ("image_output", "text_output")
    
    # The name of the function that will be executed when the node is run
    FUNCTION = "process_llm"
    
    # The category where the node will be placed in the ComfyUI menu
    CATEGORY = "NBA/LLM"

    def __init__(self):
        self.config_file = "config.json"
    
    def _add_custom_model(self, model_name):
        """Add custom model to models.json file"""
        try:
            current_models = self._load_models()
            
            # Check if model already exists
            if model_name not in current_models:
                current_models.append(model_name)
                self._save_models(current_models)
                print(f"✅ Added new model: {model_name}")
            else:
                print(f"ℹ️ Model already exists: {model_name}")
        except Exception as e:
            print(f"❌ Failed to add custom model: {e}")
    
    def _is_image_generation_model(self, model_name):
        """Check if model is an image generation model"""
        image_generation_models = [
            "gemini-2.5-flash-image-preview",
            "gemini-image",  # Possible other variants
        ]
        return any(img_model in model_name.lower() for img_model in image_generation_models)
    
    def _get_default_tensor_size(self, enable_resize, target_width, target_height):
        """Get default tensor size"""
        if enable_resize:
            return (1, target_height, target_width, 3)
        else:
            return (1, 512, 512, 3)
    
    def _create_blank_image_tensor(self, width, height):
        """Create blank image tensor of specified size (white background)"""
        # Create white image (1.0 = white in 0-1 range)
        blank_tensor = torch.ones(1, height, width, 3, dtype=torch.float32)
        return blank_tensor
        
    def _load_config(self):
        """Load configuration file"""
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception as e:
            print(f"Failed to load config file: {e}")
        return {}
    
    def _save_config(self, config):
        """Save configuration file"""
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"Failed to save config file: {e}")
    
    def _get_api_key(self, api_key_input):
        """Get API key"""
        config = self._load_config()
        
        # If new API key is entered, update config
        if api_key_input.strip():
            config['openrouter_api_key'] = api_key_input.strip()
            self._save_config(config)
            return api_key_input.strip()
        
        # Otherwise use key from config file
        return config.get('openrouter_api_key', '')
    
    def _tensor_to_base64(self, tensor, enable_resize=False, target_width=None, target_height=None):
        """Convert ComfyUI image tensor to base64 encoding with optional size adjustment"""
        # tensor shape: [H, W, C] (0-1 range)
        if tensor.dim() == 4:
            tensor = tensor.squeeze(0)  # Remove batch dimension
        
        # Convert to numpy and adjust range to 0-255
        numpy_image = (tensor.cpu().numpy() * 255).astype(np.uint8)
        
        # Convert to PIL image
        pil_image = Image.fromarray(numpy_image)
        
        # Only perform padding when resize is enabled and target size is specified
        if enable_resize and target_width is not None and target_height is not None:
            pil_image = self._pad_and_resize_image(pil_image, target_width, target_height)
        
        # Convert to base64
        buffer = io.BytesIO()
        pil_image.save(buffer, format='PNG')
        image_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
        
        return f"data:image/png;base64,{image_base64}"
    
    def _base64_to_tensor(self, base64_str, enable_resize=False, target_width=None, target_height=None, resize_method="lanczos"):
        """Convert base64 encoding to ComfyUI image tensor with optional size adjustment"""
        try:
            # Remove various possible prefixes
            prefixes = [
                'data:image/png;base64,',
                'data:image/jpeg;base64,',
                'data:image/jpg;base64,',
            ]
            
            original_str = base64_str
            for prefix in prefixes:
                if base64_str.startswith(prefix):
                    base64_str = base64_str[len(prefix):]
                    break
            
            # Clean base64 string (remove possible newlines and spaces)
            base64_str = re.sub(r'[\n\r\s]', '', base64_str)
            
            # Decode base64
            image_bytes = base64.b64decode(base64_str)
            
            # Convert to PIL image
            pil_image = Image.open(io.BytesIO(image_bytes))
            
            # Ensure RGB mode
            if pil_image.mode != 'RGB':
                pil_image = pil_image.convert('RGB')
            
            # Only perform scaling when resize is enabled and target size is specified
            if enable_resize and target_width is not None and target_height is not None:
                pil_image = self._resize_image(pil_image, target_width, target_height, resize_method)
            
            # Convert to numpy array
            numpy_image = np.array(pil_image).astype(np.float32) / 255.0
            
            # Convert to tensor and add batch dimension [1, H, W, C]
            tensor = torch.from_numpy(numpy_image).unsqueeze(0)
            
            return tensor
            
        except Exception as e:
            print(f"❌ Failed to convert base64 to tensor: {e}")
            # Return a larger default image instead of 1x1
            return torch.zeros(1, 512, 512, 3)
    
    def _url_to_tensor(self, image_url, enable_resize=False, target_width=None, target_height=None, resize_method="lanczos"):
        """Download image from URL and convert to ComfyUI image tensor with optional size adjustment"""
        try:
            # Download image
            response = requests.get(image_url, timeout=30)
            response.raise_for_status()
            
            # Convert to PIL image
            pil_image = Image.open(io.BytesIO(response.content))
            
            # Ensure RGB mode
            if pil_image.mode != 'RGB':
                pil_image = pil_image.convert('RGB')
            
            # Only perform scaling when resize is enabled and target size is specified
            if enable_resize and target_width is not None and target_height is not None:
                pil_image = self._resize_image(pil_image, target_width, target_height, resize_method)
            
            # Convert to numpy array
            numpy_image = np.array(pil_image).astype(np.float32) / 255.0
            
            # Convert to tensor and add batch dimension [1, H, W, C]
            tensor = torch.from_numpy(numpy_image).unsqueeze(0)
            
            return tensor
            
        except Exception as e:
            print(f"❌ Failed to load image from URL: {e}")
            # Return a larger default image instead of 1x1
            return torch.zeros(1, 512, 512, 3)
    
    def _call_openrouter_api(self, api_key, model, messages, seed=None):
        """Call OpenRouter API"""
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/NBA-ComfyUINode",
            "X-Title": "NBA ComfyUI Node"
        }
        
        data = {
            "model": model,
            "messages": messages
        }
        
        # Check if it's an image generation model
        is_image_generation_model = self._is_image_generation_model(model)
        
        # For image generation models, add special parameters
        if is_image_generation_model:
            # Ensure image output mode is included
            data["modalities"] = ["image", "text"]
            # Don't set max_tokens to give model enough space to generate images
            
        # Only set seed parameter for non-image generation models
        if seed is not None and not is_image_generation_model:
            data["seed"] = seed
        
        try:
            response = requests.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers=headers,
                data=json.dumps(data),
                timeout=60
            )
            
            if response.status_code == 200:
                result = response.json()
                return result
            elif response.status_code == 429:
                # Rate limit error
                try:
                    error_data = response.json()
                    return {"error": {"code": 429, "message": error_data.get("error", {}).get("message", "Rate limit exceeded")}}
                except:
                    return {"error": {"code": 429, "message": "Rate limit exceeded"}}
            else:
                try:
                    error_data = response.json()
                    return {"error": error_data.get("error", {"message": f"HTTP {response.status_code}"})}
                except:
                    return {"error": {"message": f"HTTP {response.status_code}: {response.text[:200]}"}}
                
        except Exception as e:
            print(f"❌ API call exception: {e}")
            return None
    
    def _pad_and_resize_image(self, pil_image, target_width, target_height):
        """Process image to specified size using proportional scaling + padding"""
        try:
            original_width, original_height = pil_image.size
            target_ratio = target_width / target_height
            original_ratio = original_width / original_height
            
            # First decide how to scale based on aspect ratio
            if original_ratio > target_ratio:
                # Original image is wider, scale based on width
                scale_ratio = target_width / original_width
                new_width = target_width
                new_height = int(original_height * scale_ratio)
            else:
                # Original image is taller, scale based on height
                scale_ratio = target_height / original_height
                new_width = int(original_width * scale_ratio)
                new_height = target_height
            
            # Scale image
            pil_image = pil_image.resize((new_width, new_height), Image.LANCZOS)
            
            # Calculate needed padding
            pad_width = target_width - new_width
            pad_height = target_height - new_height
            
            # Apply padding (centered)
            if pad_width > 0 or pad_height > 0:
                left_pad = pad_width // 2
                right_pad = pad_width - left_pad
                top_pad = pad_height // 2
                bottom_pad = pad_height - top_pad
                
                # Use black fill for padding area
                pil_image = ImageOps.expand(pil_image, (left_pad, top_pad, right_pad, bottom_pad), fill=(0, 0, 0))
            
            # Check if further scaling is needed (if any side exceeds 1536)
            current_width, current_height = pil_image.size
            if current_width > 1536 or current_height > 1536:
                # Maintain aspect ratio and scale to within 1536
                final_scale_ratio = min(1536 / current_width, 1536 / current_height)
                final_width = int(current_width * final_scale_ratio)
                final_height = int(current_height * final_scale_ratio)
                pil_image = pil_image.resize((final_width, final_height), Image.LANCZOS)
            
            return pil_image
            
        except Exception as e:
            print(f"❌ Image padding processing failed: {e}")
            return pil_image
    
    def _resize_image(self, pil_image, target_width, target_height, resize_method="lanczos"):
        """Scale image to target size using specified method"""
        try:
            # Choose scaling method
            method_map = {
                "bicubic": Image.BICUBIC,
                "lanczos": Image.LANCZOS,
                "bilinear": Image.BILINEAR,
                "nearest": Image.NEAREST
            }
            
            resize_filter = method_map.get(resize_method, Image.LANCZOS)
            return pil_image.resize((target_width, target_height), resize_filter)
            
        except Exception as e:
            print(f"❌ Image scaling failed: {e}")
            return pil_image

    def process_llm(self, api_key, user_prompt, text_model, seed=-1, custom_model="", system_prompt=None, 
                   enable_resize=False, target_width=1024, target_height=1024, resize_method="lanczos",
                   image_input_1=None, image_input_2=None, image_input_3=None):
        """
        Process LLM request with support for text and image generation.
        
        Args:
            api_key: OpenRouter API key
            user_prompt: User's input prompt
            text_model: Selected model from dropdown
            seed: Random seed (-1 for random)
            custom_model: Custom model name (when "Add Custom Model..." is selected)
            system_prompt: System message for the model
            enable_resize: Enable image size adjustment
            target_width: Target width for image processing
            target_height: Target height for image processing
            resize_method: Method for image resizing
            image_input_1: First image input
            image_input_2: Second image input
            image_input_3: Third image input
        
        Returns:
            Tuple containing: (output_image, output_text)
        """
        
        # Get API key
        actual_api_key = self._get_api_key(api_key)
        if not actual_api_key:
            return (torch.zeros(*self._get_default_tensor_size(enable_resize, target_width, target_height)), "❌ Error: Please provide OpenRouter API key")
        
        # Handle seed setting - Control After Generate support
        if seed == -1:
            # Random seed
            actual_seed = random.randint(0, 2147483647)
        else:
            # Fixed seed
            actual_seed = seed
        
        # Handle model selection
        if text_model == "Add Custom Model...":
            if not custom_model or not custom_model.strip():
                return (torch.zeros(1, target_height, target_width, 3), "❌ Please enter custom model name in custom_model field")
            
            # Use custom model
            selected_model = custom_model.strip()
            
            # Add new model to models.json
            self._add_custom_model(selected_model)
        else:
            # Use selected preset model
            selected_model = text_model
        
        # Prepare message content
        messages = []
        
        # Add system prompt if provided
        if system_prompt and system_prompt.strip():
            messages.append({"role": "system", "content": system_prompt.strip()})
        
        # Build user message
        user_content = []
        
        # Add text content
        if user_prompt and user_prompt.strip():
            user_content.append({
                "type": "text",
                "text": user_prompt.strip()
            })
        
        # Check if there are image inputs
        original_has_images = any([image_input_1 is not None, image_input_2 is not None, image_input_3 is not None])
        
        # If resize is enabled and no image input, auto-generate blank image for image_input_1
        auto_generated_blank = False
        if enable_resize and not original_has_images:
            image_input_1 = self._create_blank_image_tensor(target_width, target_height)
            auto_generated_blank = True
        
        # Re-check image input status (including auto-generated blank image)
        has_images = any([image_input_1 is not None, image_input_2 is not None, image_input_3 is not None])
        
        # Determine model to use
        if has_images:
            # When there are image inputs, force use of gemini-2.5-flash-image-preview:free
            actual_model = "google/gemini-2.5-flash-image-preview:free"
        else:
            # When no image inputs, use user-selected model
            actual_model = selected_model
        
        # Check if using image generation model (regardless of image inputs)
        is_image_model = self._is_image_generation_model(actual_model)
        
        if has_images:
            # Case with image inputs
            if auto_generated_blank:
                # Special handling when using auto-generated blank image
                if not user_prompt or not user_prompt.strip():
                    combined_text = "Please take a look at the size of image 1 and give a picture of a beautiful landscape with the same dimensions."
                else:
                    combined_text = f"Please take a look at the size of image 1 and give a picture of {user_prompt.strip()}"
                combined_text += "\n\nPlease return the generated image."
            else:
                # Handling when there are actual image inputs
                if not user_prompt or not user_prompt.strip():
                    combined_text = "Please analyze these images and generate a related new image. Please return the generated image."
                else:
                    combined_text = user_prompt.strip()
                    if "generate" in combined_text.lower() or "create" in combined_text.lower() or "make" in combined_text.lower():
                        combined_text += "\n\nPlease return the generated image."
            
            # Re-add text content
            user_content = [{
                "type": "text",
                "text": combined_text
            }]
            
            # Add images to user message (with padding processing)
            for i, image_input in enumerate([image_input_1, image_input_2, image_input_3], 1):
                if image_input is not None:
                    try:
                        base64_image = self._tensor_to_base64(image_input, enable_resize, target_width, target_height)
                        user_content.append({
                            "type": "image_url",
                            "image_url": {
                                "url": base64_image
                            }
                        })
                    except Exception as e:
                        print(f"❌ Failed to process image {i}: {e}")
        elif is_image_model:
            # Text-only mode but using image generation model
            combined_text = user_prompt.strip() if user_prompt else ""
            if combined_text and ("generate" in combined_text.lower() or "create" in combined_text.lower() or "make" in combined_text.lower() or "draw" in combined_text.lower() or "paint" in combined_text.lower()):
                combined_text += "\n\nPlease generate and return the corresponding image."
            elif not combined_text:
                combined_text = "Please generate an image."
            
            # Add text content
            user_content.append({
                "type": "text",
                "text": combined_text
            })
        
        # Add user message
        if len(user_content) > 1:
            # Multimedia content (including images)
            messages.append({
                "role": "user", 
                "content": user_content
            })
        elif user_content:
            # Text-only content
            messages.append({
                "role": "user",
                "content": user_content[0]["text"]
            })
        else:
            # Empty content
            messages.append({
                "role": "user",
                "content": "Please analyze the provided content."
            })
        
        # Call API
        response = self._call_openrouter_api(actual_api_key, actual_model, messages, actual_seed)
        
        if not response:
            return (torch.zeros(1, target_height, target_width, 3), "❌ API call failed")
        
        # Check for rate limit errors
        if 'error' in response:
            error_info = response['error']
            if isinstance(error_info, dict) and 'code' in error_info:
                if error_info['code'] == 429 or 'rate_limit' in str(error_info).lower():
                    error_msg = f"⚠️ Rate Limit reached: {error_info.get('message', 'Please try again later')}"
                    return (torch.zeros(1, target_height, target_width, 3), error_msg)
                else:
                    error_msg = f"❌ API Error: {error_info.get('message', str(error_info))}"
                    return (torch.zeros(1, target_height, target_width, 3), error_msg)
            else:
                error_msg = f"❌ API Error: {str(error_info)}"
                return (torch.zeros(1, target_height, target_width, 3), error_msg)
        
        if 'choices' not in response or not response['choices']:
            return (torch.zeros(1, target_height, target_width, 3), "❌ API response format error")
        
        # Get response message
        message = response['choices'][0]['message']
        response_content = message.get('content', '')
        
        # Check if response contains image data
        output_image = torch.zeros(1, target_height, target_width, 3)  # Default specified size empty image
        output_text = response_content
        found_image = False
        
        # First check message.images field
        if 'images' in message and message['images']:
            image_data = message['images'][0]
            
            try:
                if isinstance(image_data, str):
                    if image_data.startswith('data:image/'):
                        output_image = self._base64_to_tensor(image_data, enable_resize, target_width, target_height, resize_method)
                        found_image = True
                    elif image_data.startswith('http'):
                        output_image = self._url_to_tensor(image_data, enable_resize, target_width, target_height, resize_method)
                        found_image = True
                    else:
                        # Might be pure base64, add data URL prefix
                        full_data_url = f"data:image/png;base64,{image_data}"
                        output_image = self._base64_to_tensor(full_data_url, enable_resize, target_width, target_height, resize_method)
                        found_image = True
                        
                elif isinstance(image_data, dict):
                    # Handle nested image_url dictionary format
                    if 'type' in image_data and image_data['type'] == 'image_url' and 'image_url' in image_data:
                        nested_image_url = image_data['image_url']
                        if isinstance(nested_image_url, dict) and 'url' in nested_image_url:
                            image_url_value = nested_image_url['url']
                            if str(image_url_value).startswith('data:image/'):
                                output_image = self._base64_to_tensor(str(image_url_value), enable_resize, target_width, target_height, resize_method)
                            else:
                                output_image = self._url_to_tensor(str(image_url_value), enable_resize, target_width, target_height, resize_method)
                            found_image = True
                    # Handle format with direct url
                    elif 'url' in image_data:
                        url_value = str(image_data['url'])
                        if url_value.startswith('data:image/'):
                            output_image = self._base64_to_tensor(url_value, enable_resize, target_width, target_height, resize_method)
                        else:
                            output_image = self._url_to_tensor(url_value, enable_resize, target_width, target_height, resize_method)
                        found_image = True
                    # Handle format with direct data
                    elif 'data' in image_data:
                        output_image = self._base64_to_tensor(str(image_data['data']), enable_resize, target_width, target_height, resize_method)
                        found_image = True
                    
            except Exception as e:
                print(f"❌ Failed to process image: {e}")
                found_image = False
        
        # If no image found in message.images, check for embedded images in content
        if not found_image and is_image_model:
            # Check for URL and base64 format images
            url_patterns = [
                r'https?://[^\s\)]+\.(?:png|jpg|jpeg|gif|webp)',
                r'!\[.*?\]\((https?://[^\s\)]+\.(?:png|jpg|jpeg|gif|webp))\)',
                r'<img[^>]+src=["\']([^"\']+)["\'][^>]*>',
            ]
            
            base64_patterns = [
                r'data:image/png;base64,([A-Za-z0-9+/=\n\r]+)',
                r'data:image/jpeg;base64,([A-Za-z0-9+/=\n\r]+)',
                r'data:image/jpg;base64,([A-Za-z0-9+/=\n\r]+)',
            ]
            
            # Check URL format
            for pattern in url_patterns:
                matches = re.findall(pattern, response_content, re.DOTALL)
                if matches:
                    try:
                        output_image = self._url_to_tensor(matches[0], enable_resize, target_width, target_height, resize_method)
                        found_image = True
                        output_text = re.sub(pattern, "[Generated Image]", response_content, flags=re.DOTALL)
                        break
                    except Exception as e:
                        continue
            
            # Check base64 format
            if not found_image:
                for pattern in base64_patterns:
                    matches = re.findall(pattern, response_content, re.DOTALL)
                    if matches:
                        try:
                            clean_base64 = re.sub(r'[\n\r\s]', '', matches[0])
                            base64_image = f"data:image/png;base64,{clean_base64}"
                            output_image = self._base64_to_tensor(base64_image, enable_resize, target_width, target_height, resize_method)
                            found_image = True
                            output_text = re.sub(pattern, "[Generated Image]", response_content, flags=re.DOTALL)
                            break
                        except Exception as e:
                            continue
        
        return (output_image, output_text)

    @classmethod
    def IS_CHANGED(cls, **kwargs):
        """
        This method is called to determine if the node should be re-executed.
        Return a value that changes when the inputs change.
        """
        # Create a hash of all the input parameters
        input_str = json.dumps(kwargs, sort_keys=True)
        return hashlib.md5(input_str.encode()).hexdigest()
