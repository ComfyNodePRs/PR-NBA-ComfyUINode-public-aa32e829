from server import PromptServer

class AnyType(str):
    """Can be connected to any data types. Credit to pythongosssss"""

    def __ne__(self, __value: object) -> bool:
        return False

ANY = AnyType("*")

class FlowSetState:
    """
    A node that sets the state (bypass, mute, or active) for multiple nodes in ComfyUI.
    - Takes a signal input (any type) and passes it through
    - Takes a comma-separated list of node IDs
    - Takes a state selector (bypass, mute, or active)
    - Sends state commands to the frontend for each node ID
    """
    version = '1.0.0'

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "signal": (ANY, {"default": None, "tooltip": "Signal data to pass through"}),
                "node_ids": ("STRING", {"default": "0", "tooltip": "Comma-separated list of node IDs to set state"}),
                "set_state": (["active", "mute", "bypass"], {"default": "bypass", "tooltip": "Set node state: active, mute, or bypass"}),
            }
        }

    RETURN_TYPES = (ANY,)
    RETURN_NAMES = ("signal_out",)
    FUNCTION = "set_node_state"
    CATEGORY = "NBA/Logic"
    OUTPUT_NODE = True

    def set_node_state(self, signal, node_ids, set_state):
        """
        Sets the state (active, mute, or bypass) for multiple nodes and passes through the signal.
        
        Args:
            signal: The signal data to pass through
            node_ids (str): Comma-separated string of node IDs
            set_state (str): "active", "mute", or "bypass"
            
        Returns:
            tuple: The signal data passed through
        """
        # Parse comma-separated node IDs
        try:
            # Split by comma and strip whitespace
            node_id_list = [node_id.strip() for node_id in node_ids.split(',') if node_id.strip()]
            
            # Convert to integers and validate
            for node_id_str in node_id_list:
                try:
                    node_id = int(node_id_str)
                    # Send state command for each node ID based on the selected state
                    if set_state == "bypass":
                        # Send bypass state command
                        try:
                            PromptServer.instance.send_sync("impact-node-bypass-state", {
                                "node_id": node_id, 
                                "is_bypassed": True
                            })
                        except:
                            # Fallback to mute state event for bypass
                            PromptServer.instance.send_sync("impact-node-mute-state", {
                                "node_id": node_id, 
                                "is_active": False
                            })
                    elif set_state == "mute":
                        # Send mute state command
                        PromptServer.instance.send_sync("impact-node-mute-state", {
                            "node_id": node_id, 
                            "is_active": False
                        })
                    elif set_state == "active":
                        # Send active state command
                        PromptServer.instance.send_sync("impact-node-mute-state", {
                            "node_id": node_id, 
                            "is_active": True
                        })
                except ValueError:
                    print(f"Warning: Invalid node ID '{node_id_str}' - must be a number")
                    
        except Exception as e:
            print(f"Error processing node IDs: {e}")
        
        # Pass through the signal
        return (signal,)


class FlowSetBypassState:
    """
    Set bypass/active state for multiple nodes using a boolean toggle.
    - active=True  -> set nodes Active (not bypassed)
    - active=False -> set nodes Bypassed
    """
    version = '1.0.0'

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "signal": (ANY, {"default": None, "tooltip": "Signal data to pass through"}),
                "node_ids": ("STRING", {"default": "0", "tooltip": "Comma-separated list of node IDs"}),
                "active": ("BOOLEAN", {"default": True, "label_on": "active", "label_off": "bypass"}),
            }
        }

    RETURN_TYPES = (ANY,)
    RETURN_NAMES = ("signal_out",)
    FUNCTION = "set_bypass_state"
    CATEGORY = "NBA/Logic"
    OUTPUT_NODE = True

    def set_bypass_state(self, signal, node_ids, active):
        """
        Apply bypass/active state to all listed nodes. Uses frontend event 'impact-node-bypass-state'.
        """
        try:
            ids = [nid.strip() for nid in node_ids.split(',') if nid.strip()]
            for nid in ids:
                try:
                    node_id = int(nid)
                    # active=True -> is_bypassed False, active=False -> is_bypassed True
                    PromptServer.instance.send_sync("impact-node-bypass-state", {
                        "node_id": node_id,
                        "is_bypassed": not active,
                    })
                except ValueError:
                    print(f"Warning: Invalid node ID '{nid}' - must be a number")
        except Exception as e:
            print(f"Error processing node IDs: {e}")
        return (signal,)


class FlowSetMuteState:
    """
    Set mute/active state for multiple nodes using a boolean toggle.
    - active=True  -> set nodes Active (not muted)
    - active=False -> set nodes Muted
    """
    version = '1.0.0'

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "signal": (ANY, {"default": None, "tooltip": "Signal data to pass through"}),
                "node_ids": ("STRING", {"default": "0", "tooltip": "Comma-separated list of node IDs"}),
                "active": ("BOOLEAN", {"default": True, "label_on": "active", "label_off": "mute"}),
            }
        }

    RETURN_TYPES = (ANY,)
    RETURN_NAMES = ("signal_out",)
    FUNCTION = "set_mute_state"
    CATEGORY = "NBA/Logic"
    OUTPUT_NODE = True

    def set_mute_state(self, signal, node_ids, active):
        """
        Apply mute/active state to all listed nodes. Uses 'impact-node-mute-state'.
        """
        try:
            ids = [nid.strip() for nid in node_ids.split(',') if nid.strip()]
            for nid in ids:
                try:
                    node_id = int(nid)
                    PromptServer.instance.send_sync("impact-node-mute-state", {
                        "node_id": node_id,
                        "is_active": active,
                    })
                except ValueError:
                    print(f"Warning: Invalid node ID '{nid}' - must be a number")
        except Exception as e:
            print(f"Error processing node IDs: {e}")
        return (signal,)