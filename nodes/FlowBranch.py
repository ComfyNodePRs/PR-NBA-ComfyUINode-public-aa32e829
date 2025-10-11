class AnyType(str):
    """Can be connected to any data types. Credit to pythongosssss"""

    def __ne__(self, __value: object) -> bool:
        return False

ANY = AnyType("*")

class FlowBranch:
    """A conditional branch node that routes data based on a boolean condition.
    - Takes an optional signal input (any type)
    - Takes a boolean condition
    - Outputs to two paths: true and false
    - Only the path matching the condition will receive the signal data
    """
    version = '1.0.0'

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "condition": ("BOOLEAN", {"default": True, "tooltip": "Boolean condition to determine which path to take"}),
            },
            "optional": {
                "signal": (ANY, {"default": None, "tooltip": "Optional signal data to pass through"}),
            }
        }

    RETURN_TYPES = (ANY, ANY)
    RETURN_NAMES = ("true", "false")
    FUNCTION = "branch"
    CATEGORY = "NBA/Logic"

    def branch(self, condition, signal=None):
        """
        Routes the signal to either the true or false output based on the condition.
        The inactive branch is blocked from executing downstream by returning
        an ExecutionBlocker when available (new execution model), otherwise None.
        
        Args:
            condition (bool): The boolean condition to evaluate
            signal: The optional signal data to pass through
            
        Returns:
            tuple: (true_output, false_output) where only one contains the signal data
        """
        # Prepare a blocker for the inactive branch if supported
        inactive = None
        try:
            from comfy_execution.graph import ExecutionBlocker
            inactive = ExecutionBlocker(None)
        except Exception:
            inactive = None

        if condition:
            # True path executes, false path is blocked
            return (signal, inactive)
        else:
            # False path executes, true path is blocked
            return (inactive, signal)
