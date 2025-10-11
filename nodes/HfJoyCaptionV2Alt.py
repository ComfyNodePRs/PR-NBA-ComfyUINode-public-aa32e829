"""
Alternative implementation of JoyCaptionV2 using transformers library directly.
This version uses the model locally instead of through the Hugging Face Space API.
"""

from nodes import NODE_CLASS_MAPPINGS as ALL_NODE
import torch, numpy as np
from PIL import Image, ImageOps
import folder_paths, os
import re
import json
from typing import Optional, Tuple, List, Union

# Try to import transformers - graceful fallback if not available
try:
    from transformers import LlavaForConditionalGeneration, AutoProcessor, pipeline
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False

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

def sanitize_text(text: str) -> str:
    """Clean and sanitize text output"""
    if not text:
        return ""
    # Remove extra whitespace and normalize
    text = ' '.join(text.split())
    # Remove any control characters
    text = re.sub(r'[\x00-\x1f\x7f-\x9f]', '', text)
    return text.strip()

class HfJoyCaptionV2AltNode:
    """
    JoyCaption V2 Alternative Node using transformers library directly.
    This version loads the model locally for better performance and control.
    """
    
    def __init__(self):
        self.model = None
        self.processor = None
        self.model_name = "fancyfeast/llama-joycaption-beta-one-hf-llava"
        
    @classmethod
    def INPUT_TYPES(s):
        if not TRANSFORMERS_AVAILABLE:
            return {
                "required": {
                    "error_message": ("STRING", {"default": "transformers library not available. Please install: pip install transformers", "multiline": True}),
                }
            }
        
        return {
            "required": {
                "input_image": ("IMAGE",),
                "caption_type": (['Descriptive', 'Descriptive (Informal)', 'Training Prompt', 'MidJourney', 
                                  'Booru tag list', 'Booru-like tag list', 'Art Critic', 
                                  'Product Listing', 'Social Media Post', 'Photograph'], 
                                 {"default": "Descriptive"}),
                "caption_length": (['any', 'very short', 'short', 'medium-length', 'long', 'very long'], 
                                   {"default": "long"}),
            },
            "optional": {
                "custom_prompt": ("STRING", {"default": "Write a detailed description for this image.", "multiline": True}),
                "temperature": ("FLOAT", {"default": 0.6, "min": 0.1, "max": 2.0, "step": 0.1}),
                "top_p": ("FLOAT", {"default": 0.9, "min": 0.1, "max": 1.0, "step": 0.05}),
                "max_new_tokens": ("INT", {"default": 512, "min": 50, "max": 1024, "step": 50}),
                "enable_debug": ("BOOLEAN", {"default": False}),
                "load_in_4bit": ("BOOLEAN", {"default": True}),  # Memory optimization
                "device": (["auto", "cuda", "cpu"], {"default": "auto"}),
            }
        }

    CATEGORY = "NBA/HuggingFace"
    RETURN_TYPES = ("STRING", "STRING", "STRING", "STRING")  
    RETURN_NAMES = ("caption", "prompt_used", "model_info", "status")
    FUNCTION = "execute"

    def load_model(self, device="auto", load_in_4bit=True, enable_debug=False):
        """Load the model and processor"""
        if not TRANSFORMERS_AVAILABLE:
            raise ImportError("transformers library not available. Please install: pip install transformers")
        
        if self.model is None:
            try:
                if enable_debug:
                    print(f"[DEBUG] Loading model: {self.model_name}")
                
                # Load processor first
                self.processor = AutoProcessor.from_pretrained(self.model_name)
                
                # Determine device
                if device == "auto":
                    device = "cuda" if torch.cuda.is_available() else "cpu"
                
                # Load model with optimizations
                model_kwargs = {}
                if load_in_4bit and device == "cuda":
                    model_kwargs.update({
                        "load_in_4bit": True,
                        "device_map": "auto",
                        "torch_dtype": torch.float16,
                    })
                else:
                    model_kwargs["torch_dtype"] = torch.float32 if device == "cpu" else torch.float16
                
                self.model = LlavaForConditionalGeneration.from_pretrained(
                    self.model_name, 
                    **model_kwargs
                )
                
                if not load_in_4bit:
                    self.model.to(device)
                
                if enable_debug:
                    print(f"[DEBUG] Model loaded successfully on {device}")
                    
            except Exception as e:
                raise RuntimeError(f"Failed to load model: {str(e)}")

    def create_prompt(self, caption_type, caption_length, custom_prompt=""):
        """Create a prompt based on the caption type and length"""
        
        base_prompts = {
            "Descriptive": "Write a detailed, accurate description of this image.",
            "Descriptive (Informal)": "Describe this image in a casual, conversational way.",
            "Training Prompt": "Create a training prompt that describes this image for AI model training.",
            "MidJourney": "Write a MidJourney-style prompt that could generate this image.",
            "Booru tag list": "Generate booru-style tags for this image.",
            "Booru-like tag list": "Create tags similar to booru format for this image.",
            "Art Critic": "Write an art critic's analysis of this image.",
            "Product Listing": "Write a product description for this image.",
            "Social Media Post": "Create a social media caption for this image.",
            "Photograph": "Describe this photograph with technical and artistic details."
        }
        
        length_modifiers = {
            "very short": " Keep it very brief.",
            "short": " Keep it concise.",
            "medium-length": " Provide a moderate amount of detail.",
            "long": " Include detailed information.",
            "very long": " Be very comprehensive and detailed.",
            "any": ""
        }
        
        if custom_prompt:
            return custom_prompt
        
        prompt = base_prompts.get(caption_type, base_prompts["Descriptive"])
        prompt += length_modifiers.get(caption_length, "")
        
        return prompt

    def execute(self, input_image=None, caption_type="Descriptive", caption_length="long",
                custom_prompt="", temperature=0.6, top_p=0.9, max_new_tokens=512, 
                enable_debug=False, load_in_4bit=True, device="auto", error_message=None):
        
        if not TRANSFORMERS_AVAILABLE:
            return ("", "", "", "Error: transformers library not available. Please install: pip install transformers")
        
        if error_message:
            return ("", "", "", error_message)
        
        status_msg = "Processing..."
        
        try:
            # Validate inputs
            if input_image is None or input_image.size == 0:
                raise ValueError("No input image provided")
            
            # Load model if needed
            self.load_model(device=device, load_in_4bit=load_in_4bit, enable_debug=enable_debug)
            
            # Convert tensor to PIL image
            pil_image = tensor2pil(input_image)
            
            # Create prompt
            prompt = self.create_prompt(caption_type, caption_length, custom_prompt)
            
            if enable_debug:
                print(f"[DEBUG] Using prompt: {prompt}")
                print(f"[DEBUG] Image size: {pil_image.size}")
                print(f"[DEBUG] Generation params: temp={temperature}, top_p={top_p}, max_tokens={max_new_tokens}")
            
            # Prepare inputs
            inputs = self.processor(text=prompt, images=pil_image, return_tensors="pt")
            
            # Move inputs to model device if not using 4bit
            if not load_in_4bit and hasattr(self.model, 'device'):
                inputs = {k: v.to(self.model.device) if isinstance(v, torch.Tensor) else v 
                         for k, v in inputs.items()}
            
            # Generate caption
            with torch.no_grad():
                outputs = self.model.generate(
                    **inputs,
                    max_new_tokens=max_new_tokens,
                    do_sample=True,
                    temperature=temperature,
                    top_p=top_p,
                    pad_token_id=self.processor.tokenizer.pad_token_id,
                    eos_token_id=self.processor.tokenizer.eos_token_id,
                )
            
            # Decode the output
            generated_text = self.processor.batch_decode(outputs, skip_special_tokens=True)[0]
            
            # Extract only the generated part (remove the prompt)
            if prompt in generated_text:
                caption = generated_text[len(prompt):].strip()
            else:
                caption = generated_text.strip()
            
            caption = sanitize_text(caption)
            
            # Validate output
            if not caption:
                raise ValueError("No caption generated. Please try with different parameters.")
            
            # Create model info
            model_info = {
                "model": self.model_name,
                "device": device,
                "load_in_4bit": load_in_4bit,
                "parameters": {
                    "temperature": temperature,
                    "top_p": top_p,
                    "max_new_tokens": max_new_tokens
                }
            }
            model_info_str = json.dumps(model_info, indent=2)
            
            status_msg = f"Success! Generated {len(caption)} characters using local model"
            
            if enable_debug:
                print(f"[DEBUG] Generated caption length: {len(caption)}")
                print(f"[DEBUG] Status: {status_msg}")
                
            return (caption, prompt, model_info_str, status_msg)
            
        except Exception as e:
            error_msg = f"Error: {str(e)}"
            print(f"Error in JoyCaptionV2Alt: {error_msg}")
            
            model_info = {"model": self.model_name, "error": str(e)}
            return ("", "", json.dumps(model_info, indent=2), error_msg)
