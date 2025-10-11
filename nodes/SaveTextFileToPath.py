import os

class SaveTextFileToPath:
    def __init__(self):
        pass

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "text": ("STRING", {"forceInput": True}),
                "path": ("STRING", {"forceInput": True, "multiline": False}),
                "filename_prefix": ("STRING", {"forceInput": True, "default": "ComfyUI"})
            }
        }

    OUTPUT_NODE = True
    RETURN_TYPES = ()
    FUNCTION = "save_text_file"
    CATEGORY = "NBA"

    def save_text_file(self, text, path, filename_prefix):
        if not os.path.exists(path):
            os.makedirs(path, exist_ok=True)

        if text.strip() == '':
            return "There is no text specified to save! Text is empty."

        file_extension = '.txt'
        filename = f"{filename_prefix}{file_extension}"
        file_path = os.path.join(path, filename)

        self.writeTextFile(file_path, text)
        print(f"Text file '{filename_prefix}' has been saved in '{file_path.parent}'.")
        return (text, {"ui": {"string": text}})

    def writeTextFile(self, file, content):
        with open(file, 'w', encoding='utf-8', newline='\n') as f:
            f.write(content)
    