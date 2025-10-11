class AnyType(str):
    """Can be connected to any data types. Credit to pythongosssss"""

    def __ne__(self, __value: object) -> bool:
        return False

ANY = AnyType("*")

class AnyToAny:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "any": (ANY,),
            }
        }

    RETURN_TYPES = (ANY,)
    FUNCTION = "run"
    CATEGORY = "NBA/Utils"

    def run(self, any):
        return (any,)

# This part is automatically handled by __init__.py
# NODE_CLASS_MAPPINGS = {
#     "ListInfoNode": ListInfoNode
# }
# NODE_DISPLAY_NAME_MAPPINGS = {
#     "ListInfoNode": "NBA List Info"
# } 