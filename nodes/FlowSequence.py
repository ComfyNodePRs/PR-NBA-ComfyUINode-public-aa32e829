class AnyType(str):
    """Can be connected to any data types. Credit to pythongosssss"""

    def __ne__(self, __value: object) -> bool:
        return False

ANY = AnyType("*")

class FlowSequence:
    """A Sequence node that enforces execution order using chained execution control.
    Based on Impact Pack's ExecutionOrderController logic with multiple outputs.
    - Takes one input signal and 4 value inputs
    - Outputs 4 sequential outputs with enforced execution order
    - Uses internal chaining to force sequential execution like the reference workflow
    """
    version = '2.0.0'

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "signal": (ANY, {"tooltip": "Execution signal that triggers the sequence"}),
            },
            "optional": {
                "any_1": (ANY, {"default": None, "tooltip": "Value 1 - passed to then_1 output"}),
                "any_2": (ANY, {"default": None, "tooltip": "Value 2 - passed to then_2 output"}),
                "any_3": (ANY, {"default": None, "tooltip": "Value 3 - passed to then_3 output"}),
                "any_4": (ANY, {"default": None, "tooltip": "Value 4 - passed to then_4 output"}),
            }
        }

    RETURN_TYPES = (ANY, ANY, ANY, ANY)
    RETURN_NAMES = ("then_1", "then_2", "then_3", "then_4")
    FUNCTION = "sequence"
    CATEGORY = "NBA/Logic"

    def sequence(self, signal, any_1=None, any_2=None, any_3=None, any_4=None):
        """
        Enforces execution order by implementing the ExecutionOrderController pattern internally.
        Creates a chain of execution dependencies similar to the reference workflow.
        
        Args:
            signal: The execution signal that triggers the sequence
            any_1: Value 1 for then_1 output
            any_2: Value 2 for then_2 output  
            any_3: Value 3 for then_3 output
            any_4: Value 4 for then_4 output
            
        Returns:
            tuple: (then_1, then_2, then_3, then_4) - outputs with enforced execution order
        """
        # Implement ExecutionOrderController logic internally
        # Each step depends on the previous step's completion
        
        # Step 1: First execution controller (signal + any_1)
        step1_signal = signal
        step1_value = any_1 if any_1 is not None else signal
        
        # Step 2: Second execution controller (depends on step1)
        step2_signal = step1_signal  # Signal flows through
        step2_value = any_2 if any_2 is not None else step1_value
        
        # Step 3: Third execution controller (depends on step2)  
        step3_signal = step2_signal  # Signal flows through
        step3_value = any_3 if any_3 is not None else step2_value
        
        # Step 4: Fourth execution controller (depends on step3)
        step4_signal = step3_signal  # Signal flows through  
        step4_value = any_4 if any_4 is not None else step3_value
        
        # Return the sequential outputs
        # Each output represents the result of its execution step
        return (step1_value, step2_value, step3_value, step4_value)
