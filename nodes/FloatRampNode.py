import os
from typing import Union
import math

# Optional PromptServer import for preview text updates (ComfyUI runtime)
try:
    from server import PromptServer
except Exception:
    PromptServer = None

class FloatRampNode:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "start": ("FLOAT", {"default": 0.0, "min": -4096, "max": 4096, "step": 0.01}),
                "end": ("FLOAT", {"default": 1.0, "min": -4096, "max": 4096, "step": 0.01}),
                "steps_threshold": ("INT", {"default": 20, "min": 1, "max": 10000, "step": 1}),
                "ramp_type": (["linear", "linear_reverse", "ease_in", "ease_out", "ease_in_out", "exponential", "smoothstep", "bounce"],),
                "constant": ("BOOLEAN", {"default": False}),  # Constant boolean switch
                "constant_value": ("FLOAT", {"default": 0.0, "min": -4096, "max": 4096, "step": 0.01}),  # Constant value
            },
            "hidden": {
                "unique_id": "UNIQUE_ID",
            },
        }

    RETURN_TYPES = ("FLOAT",)
    RETURN_NAMES = ("value",)
    FUNCTION = "execution"
    CATEGORY = "NBA"

    def ease_in(self, x):
        return x * x

    def ease_out(self, x):
        return 1 - (1 - x) * (1 - x)

    def ease_in_out(self, x):
        return x * x * (3 - 2 * x)

    def exponential(self, x):
        return (math.exp(x) - 1) / (math.exp(1) - 1)

    def smoothstep(self, x):
        return x * x * (3 - 2 * x)

    def bounce(self, x):
        n1 = 7.5625
        d1 = 2.75

        if x < 1 / d1:
            return n1 * x * x
        elif x < 2 / d1:
            x -= 1.5 / d1
            return n1 * x * x + 0.75
        elif x < 2.5 / d1:
            x -= 2.25 / d1
            return n1 * x * x + 0.9375
        else:
            x -= 2.625 / d1
            return n1 * x * x + 0.984375

    def linear_reverse(self, x):
        """Reverse the progress linearly."""
        return 1 - x

    def execution(self, start, end, steps_threshold, ramp_type, constant, constant_value, unique_id=None):
        # If constant mode is enabled, return the constant value
        if constant:
            # Build preview list for constant mode as well
            preview_list = [round(constant_value, 4)] * (max(1, int(steps_threshold)) + 1)
            if unique_id and PromptServer is not None:
                try:
                    PromptServer.instance.send_progress_text(f"{preview_list}", unique_id)
                except Exception:
                    pass
            return (constant_value,)

        current_step = getattr(self, 'i', 0) + 1
        total_steps = getattr(self, 'total_steps', steps_threshold)

        if current_step > steps_threshold:
            return (end,)
        
        # Calculate basic progress
        progress = current_step / steps_threshold

        # Apply the selected ramp function
        if ramp_type == "linear":
            modified_progress = progress
        elif ramp_type == "linear_reverse":
            modified_progress = self.linear_reverse(progress)
        elif ramp_type == "ease_in":
            modified_progress = self.ease_in(progress)
        elif ramp_type == "ease_out":
            modified_progress = self.ease_out(progress)
        elif ramp_type == "ease_in_out":
            modified_progress = self.ease_in_out(progress)
        elif ramp_type == "exponential":
            modified_progress = self.exponential(progress)
        elif ramp_type == "smoothstep":
            modified_progress = self.smoothstep(progress)
        elif ramp_type == "bounce":
            modified_progress = self.bounce(progress)
        else:
            modified_progress = progress  # fallback to linear

        # Calculate final value
        value = start + (end - start) * modified_progress
        
        # Build and send a preview list like CreateCFGScheduleFloatList
        try:
            steps = max(1, int(steps_threshold))
            preview = []
            for step_index in range(0, steps + 1):
                p = step_index / steps_threshold
                if ramp_type == "linear":
                    mp = p
                elif ramp_type == "linear_reverse":
                    mp = self.linear_reverse(p)
                elif ramp_type == "ease_in":
                    mp = self.ease_in(p)
                elif ramp_type == "ease_out":
                    mp = self.ease_out(p)
                elif ramp_type == "ease_in_out":
                    mp = self.ease_in_out(p)
                elif ramp_type == "exponential":
                    mp = self.exponential(p)
                elif ramp_type == "smoothstep":
                    mp = self.smoothstep(p)
                elif ramp_type == "bounce":
                    mp = self.bounce(p)
                else:
                    mp = p
                preview.append(round(start + (end - start) * mp, 2))

            if unique_id and PromptServer is not None:
                try:
                    PromptServer.instance.send_progress_text(f"{preview}", unique_id)
                except Exception:
                    pass
        except Exception:
            # Non-fatal: preview is best-effort only
            pass

        return (value,)
