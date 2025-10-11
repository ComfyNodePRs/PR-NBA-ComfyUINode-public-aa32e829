"""
Gemini 2.5 Flash Image Generation Node for ComfyUI
Based on Google's Gemini API for advanced image generation and editing capabilities.

Features:
- Text-to-Image generation
- Image editing with text prompts
- Multi-image composition and style transfer
- Iterative refinement through conversation
- High-fidelity text rendering
"""

import os
import base64
import io
import json
import torch
import numpy as np
from PIL import Image
import requests
from io import BytesIO
from google import genai
from google.genai import types
import traceback

class GeminiFlashImageNode:
    """
    Advanced image generation using Gemini 2.5 Flash Image Preview model.
    
    Supports:
    - Text-to-Image generation with detailed prompts
    - Image editing using text + reference images
    - Multi-image composition and style transfer
    - Conversational iterative refinement
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "prompt": ("STRING", {
                    "multiline": True, 
                    "default": "Create a beautiful landscape with mountains and a serene lake",
                    "placeholder": "Describe the image you want to generate or edit..."
                }),
                "api_key": ("STRING", {
                    "default": "", 
                    "multiline": False,
                    "placeholder": "Your Google Gemini API Key"
                }),
                "generation_mode": ([
                    "text_to_image",
                    "image_editing", 
                    "multi_image_composition",
                    "style_transfer"
                ], {"default": "text_to_image"}),
                "image_quality": ([
                    "standard",
                    "high_quality",
                    "photorealistic"
                ], {"default": "high_quality"}),
                "aspect_ratio": ([
                    "free",
                    "square_1_1",
                    "landscape_16_9", 
                    "landscape_4_3",
                    "portrait_9_16",
                    "portrait_3_4"
                ], {"default": "free"}),
                "temperature": ("FLOAT", {
                    "default": 1.0, 
                    "min": 0.0, 
                    "max": 2.0, 
                    "step": 0.05,
                    "tooltip": "Controls creativity (0.0=deterministic, 2.0=very creative)"
                }),
            },
            "optional": {
                "seed": ("INT", {
                    "default": 0, 
                    "min": 0, 
                    "max": 2147483647,
                    "tooltip": "Set to 0 for random seed"
                }),
                "reference_image": ("IMAGE", {
                    "tooltip": "Reference image for editing or style transfer"
                }),
                "reference_images": ("IMAGE", {
                    "tooltip": "Multiple reference images for composition"
                }),
                "style_image": ("IMAGE", {
                    "tooltip": "Style reference image for style transfer"
                }),
                "editing_instruction": ("STRING", {
                    "multiline": True,
                    "default": "",
                    "placeholder": "Specific editing instructions (e.g., 'change the sky to sunset', 'add a dog in the foreground')"
                }),
            }
        }

    RETURN_TYPES = ("IMAGE", "STRING", "STRING")
    RETURN_NAMES = ("generated_image", "generation_log", "api_response")
    FUNCTION = "generate_image"
    CATEGORY = "NBA/LLM"
    
    def __init__(self):
        """Initialize logging system and API key storage"""
        self.log_messages = []
        self.node_dir = os.path.dirname(os.path.abspath(__file__))
        self.key_file = os.path.join(self.node_dir, "..", "gemini_api_key.txt")  # Store in parent directory
        
        # Check google-genai version
        try:
            import importlib.metadata
            genai_version = importlib.metadata.version('google-genai')
            self.log(f"Google GenAI version: {genai_version}")
            
            # Check version requirements
            from packaging import version
            if version.parse(genai_version) < version.parse('1.5.0'):
                self.log("WARNING: google-genai version is outdated. Please upgrade: pip install -U google-genai")
        except Exception as e:
            self.log(f"Could not check version info: {e}")
    
    def log(self, message):
        """Global logging function"""
        if hasattr(self, 'log_messages'):
            self.log_messages.append(message)
        print(f"[GeminiFlash] {message}")  # Also print to console
        return message
    
    def get_api_key(self, user_input_key):
        """Get API key, prioritizing user input"""
        # Use user input if provided
        if user_input_key and len(user_input_key.strip()) > 10:
            self.log("Using user-provided API key")
            # Save to file
            try:
                os.makedirs(os.path.dirname(self.key_file), exist_ok=True)
                with open(self.key_file, "w") as f:
                    f.write(user_input_key.strip())
                self.log("API key saved to file")
            except Exception as e:
                self.log(f"Failed to save API key: {e}")
            return user_input_key.strip()
            
        # Try to load from file
        if os.path.exists(self.key_file):
            try:
                with open(self.key_file, "r") as f:
                    saved_key = f.read().strip()
                if saved_key and len(saved_key) > 10:
                    self.log("Using saved API key")
                    return saved_key
            except Exception as e:
                self.log(f"Failed to read saved API key: {e}")
                
        # Try environment variable
        env_key = os.environ.get('GEMINI_API_KEY', '').strip()
        if env_key and len(env_key) > 10:
            self.log("Using API key from environment variable")
            return env_key
                
        self.log("WARNING: No valid API key provided")
        return ""
    
    def generate_empty_image(self, width=1024, height=1024):
        """Generate standard format empty RGB image tensor"""
        empty_image = np.ones((height, width, 3), dtype=np.float32) * 0.2
        tensor = torch.from_numpy(empty_image).unsqueeze(0)  # [1, H, W, 3]
        self.log(f"Created empty image: shape={tensor.shape}, dtype={tensor.dtype}")
        return tensor
    
    def validate_tensor(self, tensor, name="image"):
        """Validate and fix tensor format for ComfyUI compatibility"""
        try:
            if tensor is None:
                self.log(f"WARNING: {name} is None")
                return None
                
            self.log(f"Validating {name}: shape={tensor.shape}, dtype={tensor.dtype}")
            
            # Ensure correct shape: [B, H, W, C]
            if len(tensor.shape) != 4:
                self.log(f"ERROR: {name} incorrect shape: {tensor.shape}")
                return None
                
            if tensor.shape[3] != 3:  # ComfyUI expects [B, H, W, C] format
                self.log(f"ERROR: {name} incorrect channels: {tensor.shape[3]}")
                return None
                
            # Ensure float32
            if tensor.dtype != torch.float32:
                self.log(f"Converting {name} dtype: {tensor.dtype} -> torch.float32")
                tensor = tensor.to(dtype=torch.float32)
                
            # Ensure contiguous memory
            if not tensor.is_contiguous():
                self.log(f"Making {name} memory contiguous")
                tensor = tensor.contiguous()
                
            # Ensure values are in [0, 1] range
            min_val = tensor.min().item()
            max_val = tensor.max().item()
            
            if min_val < 0 or max_val > 1:
                self.log(f"Clamping {name} values: [{min_val}, {max_val}] -> [0, 1]")
                tensor = torch.clamp(tensor, 0.0, 1.0)
                
            return tensor
        except Exception as e:
            self.log(f"Tensor validation error: {e}")
            traceback.print_exc()
            return None
    
    def build_aspect_ratio_prompt(self, base_prompt, aspect_ratio):
        """Build prompt with aspect ratio instructions"""
        if aspect_ratio == "free":
            return base_prompt
        
        aspect_prompts = {
            "square_1_1": "Generate as a square image where width equals height. ",
            "landscape_16_9": "Generate as a wide landscape image in 16:9 aspect ratio. ",
            "landscape_4_3": "Generate as a landscape image in 4:3 aspect ratio. ",
            "portrait_9_16": "Generate as a tall portrait image in 9:16 aspect ratio. ",
            "portrait_3_4": "Generate as a portrait image in 3:4 aspect ratio. "
        }
        
        return aspect_prompts.get(aspect_ratio, "") + base_prompt
    
    def build_quality_prompt(self, base_prompt, quality):
        """Build prompt with quality instructions"""
        quality_prompts = {
            "standard": base_prompt,
            "high_quality": "Create a high-quality, detailed image with excellent composition and lighting. " + base_prompt,
            "photorealistic": "Create a photorealistic, high-resolution image with exceptional detail, realistic lighting, and professional composition. " + base_prompt
        }
        
        return quality_prompts.get(quality, base_prompt)
    
    def prepare_reference_images(self, reference_image=None, reference_images=None, style_image=None):
        """Prepare reference images for API request"""
        contents = []
        image_count = 0
        
        def process_image_batch(images, image_type):
            nonlocal image_count
            processed = []
            
            if images is None:
                return processed
                
            try:
                batch_size = images.shape[0]
                self.log(f"Processing {batch_size} {image_type} images")
                
                for i in range(min(batch_size, 3)):  # Limit to 3 images as per API docs
                    # Get single image and convert to PIL
                    img_array = images[i].cpu().numpy()
                    img_array = (img_array * 255).astype(np.uint8)
                    pil_image = Image.fromarray(img_array)
                    
                    # Convert to bytes
                    img_byte_arr = BytesIO()
                    pil_image.save(img_byte_arr, format='PNG')
                    img_byte_arr.seek(0)
                    image_bytes = img_byte_arr.read()
                    
                    # Add to contents
                    img_part = {
                        "inline_data": {
                            "mime_type": "image/png", 
                            "data": image_bytes
                        }
                    }
                    processed.append(img_part)
                    image_count += 1
                    
                    self.log(f"Processed {image_type} image {i+1}: {pil_image.width}x{pil_image.height}")
                    
            except Exception as e:
                self.log(f"Error processing {image_type} images: {e}")
                
            return processed
        
        # Process reference images
        if reference_image is not None:
            contents.extend(process_image_batch(reference_image, "reference"))
        
        if reference_images is not None:
            contents.extend(process_image_batch(reference_images, "multi-reference"))
            
        if style_image is not None:
            contents.extend(process_image_batch(style_image, "style"))
        
        return contents, image_count
    
    def build_generation_prompt(self, prompt, generation_mode, editing_instruction, image_count):
        """Build the final generation prompt based on mode and inputs"""
        
        mode_instructions = {
            "text_to_image": "Create a detailed image of: ",
            "image_editing": "Edit the provided reference image. " + (editing_instruction + " " if editing_instruction else ""),
            "multi_image_composition": "Compose a new image using elements from the provided reference images. ",
            "style_transfer": "Apply the style from the style reference image to create: "
        }
        
        base_instruction = mode_instructions.get(generation_mode, "Create an image of: ")
        
        # Add context about reference images
        if image_count > 0:
            if generation_mode == "image_editing":
                base_instruction += "Use the reference image as the base for editing. "
            elif generation_mode == "multi_image_composition":
                base_instruction += f"Use the {image_count} reference images as sources for composition. "
            elif generation_mode == "style_transfer":
                base_instruction += "Use the provided images for style reference. "
        
        return base_instruction + prompt
    
    def generate_image(self, prompt, api_key, generation_mode, image_quality, aspect_ratio, temperature, 
                      seed=0, reference_image=None, reference_images=None, style_image=None, editing_instruction=""):
        """Main image generation function"""
        
        # Reset logs
        self.log_messages = []
        response_text = ""
        
        try:
            # Get API key
            actual_api_key = self.get_api_key(api_key)
            
            if not actual_api_key:
                error_msg = "ERROR: No valid API key provided. Please provide your Google Gemini API key."
                self.log(error_msg)
                instructions = "\n\nInstructions:\n1. Get your API key from https://ai.google.dev/\n2. Enter it in the 'api_key' field\n3. The key will be saved for future use"
                return (self.generate_empty_image(), error_msg + instructions, "No API key")
            
            # Create client
            client = genai.Client(api_key=actual_api_key)
            
            # Handle seed
            if seed == 0:
                import random
                seed = random.randint(1, 2**31 - 1)
                self.log(f"Generated random seed: {seed}")
            else:
                self.log(f"Using provided seed: {seed}")
            
            # Build prompts with quality and aspect ratio
            enhanced_prompt = self.build_quality_prompt(prompt, image_quality)
            final_prompt = self.build_aspect_ratio_prompt(enhanced_prompt, aspect_ratio)
            
            # Prepare reference images
            image_contents, image_count = self.prepare_reference_images(
                reference_image, reference_images, style_image
            )
            
            # Build generation prompt
            generation_prompt = self.build_generation_prompt(
                final_prompt, generation_mode, editing_instruction, image_count
            )
            
            # Build request contents
            contents = [{"text": generation_prompt}]
            contents.extend(image_contents)
            
            # Generation config
            gen_config = types.GenerateContentConfig(
                temperature=temperature,
                seed=seed,
                response_modalities=['Text', 'Image']
            )
            
            self.log(f"Generating with mode: {generation_mode}, quality: {image_quality}")
            self.log(f"Temperature: {temperature}, Seed: {seed}, Reference images: {image_count}")
            
            # Call Gemini API
            response = client.models.generate_content(
                model="gemini-2.5-flash-image-preview",
                contents=contents,
                config=gen_config
            )
            
            self.log("API response received, processing...")
            
            if not hasattr(response, 'candidates') or not response.candidates:
                self.log("API response contains no candidates")
                log_text = "\n".join(self.log_messages)
                return (self.generate_empty_image(), log_text, "Empty response")
            
            # Process response
            image_found = False
            
            for part in response.candidates[0].content.parts:
                # Handle text response
                if hasattr(part, 'text') and part.text is not None:
                    text_content = part.text
                    response_text += text_content
                    self.log(f"API returned text: {text_content[:100]}...")
                
                # Handle image response
                elif hasattr(part, 'inline_data') and part.inline_data is not None:
                    self.log("Processing returned image data...")
                    try:
                        image_data = part.inline_data.data
                        
                        # Create PIL image from bytes
                        buffer = BytesIO(image_data)
                        pil_image = Image.open(buffer)
                        self.log(f"Generated image: {pil_image.width}x{pil_image.height}, format: {pil_image.format}")
                        
                        # Ensure RGB mode
                        if pil_image.mode != 'RGB':
                            pil_image = pil_image.convert('RGB')
                        
                        # Convert to ComfyUI tensor format [B, H, W, C]
                        img_array = np.array(pil_image).astype(np.float32) / 255.0
                        img_tensor = torch.from_numpy(img_array).unsqueeze(0)
                        
                        # Validate tensor
                        validated_tensor = self.validate_tensor(img_tensor)
                        if validated_tensor is not None:
                            self.log("Image generation successful!")
                            log_text = "\n".join(self.log_messages)
                            return (validated_tensor, log_text, response_text or "Image generated successfully")
                        else:
                            self.log("Tensor validation failed")
                            
                        image_found = True
                        
                    except Exception as e:
                        self.log(f"Image processing error: {e}")
                        traceback.print_exc()
            
            # No valid image found
            if not image_found:
                self.log("No valid image found in API response")
            
            log_text = "\n".join(self.log_messages)
            return (self.generate_empty_image(), log_text, response_text or "Generation failed")
        
        except Exception as e:
            error_msg = f"Generation error: {str(e)}"
            self.log(error_msg)
            traceback.print_exc()
            
            log_text = "\n".join(self.log_messages)
            return (self.generate_empty_image(), log_text, error_msg)
