import yaml
import os
from typing import Union, Dict, Any

class MultiSlider:
    SLIDER_SETTINGS = {
        'count': 5,
        'min_value': -1.0,
        'max_value': 1.0,
        'default_value': 0.0,
        'step': 0.1
    }

    @classmethod
    def INPUT_TYPES(cls):
        required = {
            f"value_{i}": ("FLOAT", {
                "default": cls.SLIDER_SETTINGS['default_value'],
                "min": cls.SLIDER_SETTINGS['min_value'],
                "max": cls.SLIDER_SETTINGS['max_value'],
                "step": cls.SLIDER_SETTINGS['step'],
                "display": "slider"
            }) for i in range(cls.SLIDER_SETTINGS['count'])
        }
        return {"required": required}

    RETURN_TYPES = tuple(["FLOAT" for _ in range(SLIDER_SETTINGS['count'])])
    RETURN_NAMES = tuple([f"value_{str(i).zfill(2)}" for i in range(SLIDER_SETTINGS['count'])])
    FUNCTION = "multiple_sliders"
    CATEGORY = "NBA"

    @staticmethod
    def is_valid_float(value: Any) -> bool:
        try:
            float_val = float(value)
            return not (isinstance(float_val, bool) or float_val != float_val)  # Check for NaN
        except (TypeError, ValueError):
            return False

    @classmethod
    def validate_value(cls, value: Any) -> bool:
        if not cls.is_valid_float(value):
            return False
        float_val = float(value)
        return cls.SLIDER_SETTINGS['min_value'] <= float_val <= cls.SLIDER_SETTINGS['max_value']

    @classmethod
    def VALIDATE_INPUTS(cls, **kwargs: Dict[str, Any]) -> bool:
        if not isinstance(kwargs, dict):
            return False

        for i in range(cls.SLIDER_SETTINGS['count']):
            slider_key = f"value_{i}"
            if slider_key not in kwargs or not cls.validate_value(kwargs[slider_key]):
                return False
        return True

    def multiple_sliders(self, **kwargs: Dict[str, Any]) -> tuple:
        values = []
        for i in range(self.SLIDER_SETTINGS['count']):
            value = float(kwargs[f"value_{i}"])
            # Clamp value to valid range
            value = max(min(value, self.SLIDER_SETTINGS['max_value']),
                       self.SLIDER_SETTINGS['min_value'])
            values.append(value)
        return tuple(values)
