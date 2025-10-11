import random


class AnyType(str):
    """Can be connected to any data types. Credit to pythongosssss"""

    def __ne__(self, __value: object) -> bool:
        return False


ANY = AnyType("*")


class FlowAnyGate:
    """An Any Gate node with multiple inputs and a single output.
    Opposite of MultiGate: any input can trigger the same output action.

    - Accepts up to 5 inputs
    - Emits a single output
    - When multiple inputs are present, selection can be controlled by index or random
    """

    version = '1.0.0'

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "index": ("INT", {"default": 0, "min": 0, "max": 4, "tooltip": "Preferred input index when multiple inputs are present (0-4)"}),
                "random_mode": ("BOOLEAN", {"default": False, "tooltip": "When multiple inputs are present, choose randomly"}),
            },
            "optional": {
                "in_0": (ANY, {"default": None, "tooltip": "Input 0"}),
                "in_1": (ANY, {"default": None, "tooltip": "Input 1"}),
                "in_2": (ANY, {"default": None, "tooltip": "Input 2"}),
                "in_3": (ANY, {"default": None, "tooltip": "Input 3"}),
                "in_4": (ANY, {"default": None, "tooltip": "Input 4"}),
            },
            "hidden": {
                "my_unique_id": "UNIQUE_ID",
            },
        }

    RETURN_TYPES = (ANY,)
    RETURN_NAMES = ("out",)
    FUNCTION = "anygate"
    CATEGORY = "NBA/Logic"

    def anygate(self, index, random_mode, in_0=None, in_1=None, in_2=None, in_3=None, in_4=None, my_unique_id=None):
        """
        Routes any of the provided inputs to a single output. If multiple inputs are
        available in the same execution, selection is determined by index or random.

        Args:
            index (int): Preferred input index when multiple inputs are present (0-4)
            random_mode (bool): Choose among available inputs randomly when True
            in_0..in_4: Optional inputs
            my_unique_id: Unique identifier for this node instance (unused; reserved)

        Returns:
            tuple: (out,) - the selected input value or None if no inputs provided
        """
        inputs = [in_0, in_1, in_2, in_3, in_4]
        available_indices = [i for i, v in enumerate(inputs) if v is not None]

        if not available_indices:
            return (None,)

        if random_mode:
            chosen_index = random.choice(available_indices)
        else:
            preferred = max(0, min(4, index))
            chosen_index = preferred if preferred in available_indices else available_indices[0]

        return (inputs[chosen_index],)


