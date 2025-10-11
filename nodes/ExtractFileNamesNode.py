class ExtractFileNamesNode:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "paths": ("STRING", {})  # Expecting a batch of paths as strings
            },
            "optional": {},
            "hidden": {}
        }

    RETURN_TYPES = ("STRING",)  # Output will be a list of file names as strings
    RETURN_NAMES = ("file_names",)
    FUNCTION = "extract_file_names"
    CATEGORY = "NBA"  # You can choose an appropriate category

    def extract_file_names(self, paths):
        import os
        # Extract the file name from each path
        file_names = [os.path.basename(path) for path in paths]
        return (file_names,)
    
    
