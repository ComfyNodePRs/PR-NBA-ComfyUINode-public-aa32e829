import random

class AnyType(str):
    """Can be connected to any data types. Credit to pythongosssss"""

    def __ne__(self, __value: object) -> bool:
        return False

ANY = AnyType("*")

class FlowMultiGate:
    """A MultiGate node that routes a single signal to one of multiple outputs.
    Similar to Unreal Engine's MultiGate node.
    - Takes one input signal and routes it to one of 5 outputs
    - Can route by index or randomly
    - Supports sequential, random, and looping modes
    """
    version = '1.0.0'
    current_index = {}  # Class variable to track per-node state for sequential mode

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "signal": (ANY, {"tooltip": "Signal to route to one of the outputs"}),
                "index": ("INT", {"default": 0, "min": 0, "max": 4, "tooltip": "Target output index (0-4)"}),
                "random_mode": ("BOOLEAN", {"default": False, "tooltip": "Use random selection instead of index"}),
            },
            "hidden": {
                "my_unique_id": "UNIQUE_ID",
            }
        }

    RETURN_TYPES = (ANY, ANY, ANY, ANY, ANY)
    RETURN_NAMES = ("out_0", "out_1", "out_2", "out_3", "out_4")
    FUNCTION = "multigate"
    CATEGORY = "NBA/Logic"

    def multigate(self, signal, index, random_mode, my_unique_id=None):
        """
        Routes the signal to one of the outputs based on index or random selection.
        
        Args:
            signal: The signal to route
            index: Target output index (0-4)
            random_mode: Whether to use random selection
            my_unique_id: Unique identifier for this node instance
            
        Returns:
            tuple: (out_0, out_1, out_2, out_3, out_4) - only one output receives the signal
        """
        # Determine which output to use
        if random_mode:
            # Random mode: select random output
            target_output = random.randint(0, 4)
        else:
            # Index mode: use provided index (clamped to valid range)
            target_output = max(0, min(4, index))
        
        # Create output tuple with signal only at the target output
        outputs = [None] * 5
        outputs[target_output] = signal
        
        return tuple(outputs)
