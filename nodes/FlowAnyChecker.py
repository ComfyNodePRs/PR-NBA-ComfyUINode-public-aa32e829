from comfy.model_management import InterruptProcessingException

class AnyType(str):
    """Can be connected to any data types. Credit to pythongosssss"""

    def __ne__(self, __value: object) -> bool:
        return False

ANY = AnyType("*")

class FlowAnyChecker:
    """A node to check any data type and control workflow flow.
    - 'pass_trigger' is hidden from the UI, only accessible via JS for the Pass button.
    - Can be used to control data flow and add conditional processing.
    """
    version = '1.0.0'
    last_pass_trigger = {}  # Class variable to track per-node state

    def __init__(self):
        pass

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "data": (ANY, {"tooltip": "Any data type to process"}),
                "mode": (["interrupt", "always stop", "pass through"], {"default": "pass through", "tooltip": "How to handle the data flow"}),
                "pass_trigger": ("INT", {"default": 0, "tooltip": "Press the button to allow data to pass through."}),
            },
            "hidden": {
                "my_unique_id": "UNIQUE_ID",
            },
        }

    RETURN_TYPES = (ANY,)
    RETURN_NAMES = ("data",)
    FUNCTION = "check"
    CATEGORY = "NBA/flow"
    OUTPUT_NODE = True

    def check(self, data, mode, pass_trigger, my_unique_id):
        if my_unique_id not in FlowAnyChecker.last_pass_trigger:
            FlowAnyChecker.last_pass_trigger[my_unique_id] = 0
        
        last_trigger = FlowAnyChecker.last_pass_trigger[my_unique_id]
        pass_button_pressed = pass_trigger != last_trigger

        if pass_button_pressed:
            FlowAnyChecker.last_pass_trigger[my_unique_id] = pass_trigger
            return (data,)

        if mode == "pass through":
            # Always allow data to pass through, no blocking
            return (data,)
        elif mode == "interrupt":
            raise InterruptProcessingException()
        elif mode == "always stop":
            return (None,)
    
    @classmethod
    def IS_CHANGED(cls, **kwargs):
        """Force re-execution when inputs change"""
        return float("NaN") 