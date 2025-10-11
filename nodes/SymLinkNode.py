class AnyType(str):
    def __ne__(self, __value: object) -> bool:
        return False

class SymLinkNode:
    """
    A custom ComfyUI node to create symbolic links (symlinks) with configurable types
    and an activation/deactivation toggle. It checks if the symlink already exists
    and handles deactivation gracefully.
    """

    def __init__(self):
        self.active = True  # Default to active

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "link_type": (["Folder symbolic link", "File symbolic link"], {
                    "default": "Folder symbolic link",
                    "display": "dropdown"
                }),
                "link_folder": ("STRING", {
                    "default": "",
                    "display": "text",
                    "multiline": False
                }),
                "link_name": ("STRING", {
                    "default": "",
                    "display": "text",
                    "multiline": False
                }),
                "destination_folder": ("STRING", {
                    "default": "",
                    "display": "text",
                    "multiline": False
                }),
                "activate_node": (["Activate", "Deactivate"], {
                    "default": "Activate",
                    "display": "dropdown"
                }),
            },
        }

    RETURN_TYPES = (AnyType("*"),)

    FUNCTION = "process"

    CATEGORY = "NBA/File Management"

    def process(self, link_type, link_folder, link_name, destination_folder, activate_node):
        """
        Create a symbolic link based on the input parameters. Handles existing links
        and deactivation mode gracefully.
        """
        import os

        # Generate the full path for the symlink
        link_path = os.path.join(link_folder, link_name)

        # Check if the node is deactivated
        if activate_node == "Deactivate":
            print("Node is deactivated. Returning the link name as output.")
            return (link_name,)

        # Check if the symbolic link already exists
        if os.path.exists(link_path):
            if os.path.islink(link_path):
                # Confirm it is a valid symlink
                target = os.readlink(link_path)
                print(f"Symlink already exists: {link_path} -> {target}")
                return (link_name,)
            else:
                print(f"Error: A file or directory already exists at {link_path}, but it is not a symlink.")
                return (None,)

        # Create a new symlink
        try:
            is_folder = link_type == "Folder symbolic link"
            os.symlink(destination_folder, link_path, target_is_directory=is_folder)
            print(f"Successfully created a {link_type} at {link_path} pointing to {destination_folder}.")
            return (link_name,)

        except Exception as e:
            print(f"Error creating symbolic link: {e}")
            return (None,)