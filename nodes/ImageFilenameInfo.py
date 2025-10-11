class ImageFilenameInfo:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image": ("IMAGE",)
            }
        }

    RETURN_TYPES = ("STRING", "STRING", "STRING")
    RETURN_NAMES = ("filename", "name", "extension")
    FUNCTION = "ImageFilenameInfo"
    CATEGORY = "NBA"

    def ImageFilenameInfo(self, image):
        # The image object from Load Image usually has _filename attribute
        filename = getattr(image, "_filename", None)

        if filename is None:
            return ("unknown", "unknown", "unknown")

        base = os.path.basename(filename)  # e.g. example.png
        name, ext = os.path.splitext(base)  # -> ('example', '.png')

        return (base, name, ext)
