import comfy.sd
import nodes


class DualConditionNode:
    def __init__(self):
        pass

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "conditioning_1": ("STRING", {"multiline": True, "default": "photo, interior, refrigerator, light grey, reflective"}),
                "conditioning_2": ("STRING", {"multiline": True, "default": "embedding:SDXL\\neg_ziprealism_xl,"}),
            },
            "optional": {
                "clip": ("CLIP", {}),
            }
        }

    RETURN_TYPES = ("CONDITIONING", "CONDITIONING", "CONDITIONING", "STRING",)
    RETURN_NAMES = ("cond_1", "cond_2", "cond_combined", "text_concat",)
    FUNCTION = "generate_conditioning"
    CATEGORY = "NBA"

    def generate_conditioning(self, conditioning_1, conditioning_2, clip=None):
        # Concatenate text
        cond_3_text = f"{conditioning_1}, {conditioning_2}"

        # If clip is provided, encode the text into conditionings
        if clip:
            encoder = nodes.CLIPTextEncode()
            cond_1 = encoder.encode(clip=clip, text=conditioning_1)[0]
            cond_2 = encoder.encode(clip=clip, text=conditioning_2)[0]
            combined_conditioning = encoder.encode(clip=clip, text=cond_3_text)[0]
        else:
            cond_1, cond_2, combined_conditioning = None, None, None  # No CLIP, return None for conditioning

        # Return conditioning outputs and concatenated text
        return cond_1, cond_2, combined_conditioning, cond_3_text
