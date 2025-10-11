import torch
import numpy as np

class ListInfoNode:
    """
    A node to extract information from a list, such as its length and specific items.
    """
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "input_list": ("LIST",),
                "index": ("INT", {"default": 0, "min": 0}),
            }
        }

    RETURN_TYPES = ("INT", "*", "*", "*",)
    RETURN_NAMES = ("count", "first_item", "last_item", "selected_item",)
    FUNCTION = "get_list_info"
    CATEGORY = "NBA/lists"

    def get_list_info(self, input_list, index):
        """
        Extracts information from the input list.
        """
        count = len(input_list)
        
        if count == 0:
            # Handle empty list case
            return (0, None, None, None)

        first_item = input_list[0]
        last_item = input_list[-1]
        
        # Clamp index to be within the valid range
        clamped_index = max(0, min(index, count - 1))
        selected_item = input_list[clamped_index]

        return (count, first_item, last_item, selected_item)

# This part is automatically handled by __init__.py
# NODE_CLASS_MAPPINGS = {
#     "ListInfoNode": ListInfoNode
# }
# NODE_DISPLAY_NAME_MAPPINGS = {
#     "ListInfoNode": "NBA List Info"
# } 