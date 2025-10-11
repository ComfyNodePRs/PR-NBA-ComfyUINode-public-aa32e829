class AnyType(str):
    """Can be connected to any data types. Credit to pythongosssss"""

    def __ne__(self, __value: object) -> bool:
        return False

ANY = AnyType("*")

class FlowGate:
    """A Gate node that controls execution flow, similar to Unreal Engine's Gate.
    - Takes execution signals and controls whether they pass through
    - Can be opened, closed, or toggled via inputs
    - Maintains state between executions
    """
    version = '1.0.0'
    gate_states = {}  # Class variable to track per-node state

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "optional": {
                "signal": (ANY, {"tooltip": "Execution signal to pass through the gate"}),
                "open": (ANY, {"default": None, "tooltip": "Signal to open the gate"}),
                "close": (ANY, {"default": None, "tooltip": "Signal to close the gate"}),
                "toggle": ("BOOLEAN", {"default": False, "tooltip": "Toggle the gate state"}),
            },
            "hidden": {
                "my_unique_id": "UNIQUE_ID",
            }
        }

    RETURN_TYPES = (ANY,)
    RETURN_NAMES = ("exit",)
    FUNCTION = "gate"
    CATEGORY = "NBA/Logic"

    def gate(self, signal=None, open=None, close=None, toggle=False, my_unique_id=None):
        """
        Controls execution flow through the gate based on open/close/toggle inputs.
        
        Args:
            signal: The execution signal to potentially pass through
            open: Signal to open the gate (output when gate is open)
            close: Signal to close the gate (output when gate is closed)
            toggle: Boolean to toggle gate state
            my_unique_id: Unique identifier for this node instance
            
        Returns:
            tuple: (exit_signal,) - outputs 'open' value if gate is open, 'close' value if closed
        """
        # Initialize per-node gate state
        if my_unique_id not in FlowGate.gate_states:
            FlowGate.gate_states[my_unique_id] = True  # Default to open
        
        # Update gate state based on inputs
        if open is not None:
            FlowGate.gate_states[my_unique_id] = True
        if close is not None:
            FlowGate.gate_states[my_unique_id] = False
        if toggle:
            FlowGate.gate_states[my_unique_id] = not FlowGate.gate_states[my_unique_id]
        
        # Output based on gate state
        if FlowGate.gate_states[my_unique_id]:
            return (open,)  # Gate is open, output 'open' value
        else:
            return (close,)  # Gate is closed, output 'close' value
