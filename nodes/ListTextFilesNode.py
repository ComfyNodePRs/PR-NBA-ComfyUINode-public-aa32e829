import os

class ListTextFilesNode:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "path": ("STRING", {"default": "", "multiline": False, "placeholder": "Text Directory Path"})  # Path to the directory containing text files
            },
            "optional": {
                "text_load_cap": ("INT", {"default": 0, "min": 0, "step": 1}),  # Limit the number of text files loaded
                "start_index": ("INT", {"default": 0, "min": 0, "step": 1}),  # Start loading from this index
            },
            "hidden": {}
        }

    RETURN_TYPES = ("STRING", "STRING", "STRING")  # Output will be strings of text content, file names, and the path
    RETURN_NAMES = ("texts", "file_names", "path")
    OUTPUT_IS_LIST = (True, True, False)
    FUNCTION = "list_text_files"
    CATEGORY = "NBA"  # Category in ComfyUI where this node will appear

    def list_text_files(self, path, text_load_cap=0, start_index=0):
        if os.path.isdir(path):
            path = os.path.abspath(path)
            texts = []
            file_names = []

            # Load each text file and collect filenames
            file_list = sorted([file for file in os.listdir(path) if file.endswith('.txt')])
            file_list = file_list[start_index:]  # Apply the start_index offset

            for count, file in enumerate(file_list):
                if text_load_cap and count >= text_load_cap:
                    break  # Limit the number of text files loaded if text_load_cap is set
                with open(os.path.join(path, file), 'r', encoding='utf-8') as file_content:
                    texts.append(file_content.read())
                file_names.append(os.path.splitext(file)[0])  # Get filename without extension

            return (texts, file_names, path)

        else:
            raise ValueError("The provided path does not exist or is not accessible.")

class TextConcatNode:
    # takes 7 text inputs and concatenates them into a single string
    # with an option for delimiter between each text input
    @classmethod
    def INPUT_TYPES(cls):
        delimiter_choices = {'default': ','}
        text_param = {'forceInput': True, 'default': '', 'multiline': True}
        return {
            'required': {},
            'optional': {
                'text1': ('STRING', text_param),
                'delimiter1': ('STRING', delimiter_choices),
                'text2': ('STRING', text_param),
                'delimiter2': ('STRING', delimiter_choices),
                'text3': ('STRING', text_param),
                'delimiter3': ('STRING', delimiter_choices),
                'text4': ('STRING', text_param),
                'delimiter4': ('STRING', delimiter_choices),
                'text5': ('STRING', text_param),
                'delimiter5': ('STRING', delimiter_choices),
                'text6': ('STRING', text_param),
                'delimiter6': ('STRING', delimiter_choices),
                'text7': ('STRING', text_param),
            }
        }

    RETURN_TYPES = ('STRING',)
    FUNCTION = 'concat'
    CATEGORY = 'NBA'

    def concat(self, text1='', delimiter1=',', text2='', delimiter2=',', text3='', delimiter3=',', text4='', delimiter4=',', text5='', delimiter5=',', text6='', delimiter6=',', text7=''):
        # concatenate the strings with the specified delimiters
        texts = []
        if text1:
            texts.append(text1)
        if text2:
            texts.append(f"{delimiter1}\n{text2}")
        if text3:
            texts.append(f"{delimiter2}\n{text3}")
        if text4:
            texts.append(f"{delimiter3}\n{text4}")
        if text5:
            texts.append(f"{delimiter4}\n{text5}")
        if text6:
            texts.append(f"{delimiter5}\n{text6}")
        if text7:
            texts.append(f"{delimiter6}\n{text7}")

        # Join the texts while ensuring no trailing delimiters are added for missing text
        cleaned_texts = []
        for i in range(0, len(texts), 2):
            if texts[i]:
                cleaned_texts.append(texts[i])
                if i+1 < len(texts) and texts[i+1]:
                    cleaned_texts.append(texts[i+1])
        
        text = ''.join(cleaned_texts)
        return (text,)
    
    RETURN_NAMES = ('joined_text',)
