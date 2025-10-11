import os
from typing import Union
import math

class FloatRampNodeV2:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "start": ("FLOAT", {"default": 0.0, "min": -4096, "max": 4096, "step": 0.01}),
                "end": ("FLOAT", {"default": 1.0, "min": -4096, "max": 4096, "step": 0.01}),
                "steps_start": ("INT", {"default": 0, "min": 0, "max": 10000, "step": 1}),
                "steps_threshold": ("INT", {"default": 20, "min": 1, "max": 10000, "step": 1}),
                "ramp_type": (["linear", "linear_reverse", "ease_in", "ease_out", "ease_in_out", "exponential", "smoothstep", "bounce"],),
                "constant": ("BOOLEAN", {"default": False}),  # Constant boolean switch
                "constant_value": ("FLOAT", {"default": 0.0, "min": -4096, "max": 4096, "step": 0.01}),  # Constant value
            }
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

    def execution(self, start, end, steps_start, steps_threshold, ramp_type, constant, constant_value):
        # If constant mode is enabled, return the constant value
        if constant:
            return (constant_value,)

        current_step = getattr(self, 'i', 0) + 1
        total_steps = getattr(self, 'total_steps', steps_threshold)

        # If we haven't reached the start step yet, return the start value
        if current_step <= steps_start:
            return (start,)

        # If we've exceeded the threshold, return the end value
        if current_step > steps_threshold:
            return (end,)
        
        # Calculate progress within the ramp period (after steps_start)
        ramp_steps = steps_threshold - steps_start
        ramp_progress = (current_step - steps_start) / ramp_steps

        # Apply the selected ramp function
        if ramp_type == "linear":
            modified_progress = ramp_progress
        elif ramp_type == "linear_reverse":
            modified_progress = self.linear_reverse(ramp_progress)
        elif ramp_type == "ease_in":
            modified_progress = self.ease_in(ramp_progress)
        elif ramp_type == "ease_out":
            modified_progress = self.ease_out(ramp_progress)
        elif ramp_type == "ease_in_out":
            modified_progress = self.ease_in_out(ramp_progress)
        elif ramp_type == "exponential":
            modified_progress = self.exponential(ramp_progress)
        elif ramp_type == "smoothstep":
            modified_progress = self.smoothstep(ramp_progress)
        elif ramp_type == "bounce":
            modified_progress = self.bounce(ramp_progress)
        else:
            modified_progress = ramp_progress  # fallback to linear

        # Calculate final value
        value = start + (end - start) * modified_progress
        
        return (value,)
