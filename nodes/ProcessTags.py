import os
from PIL import Image
import torch
import numpy as np
import torchvision.transforms as transforms
import re  # Import regex

# PIL to Tensor
def pil2tensor(image):
    return torch.from_numpy(np.array(image).astype(np.float32) / 255.0).unsqueeze(0)

class ProcessTagsNode:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "tags": ("STRING", {"multiline": True, "placeholder": "Enter tags separated by commas"})  # Input tags
            },
            "optional": {
                "clean_whitespace": ("BOOLEAN", {"default": True, "label_on": "Clean Whitespace", "label_off": "Keep Whitespace"}),
                "clean_underscore": ("BOOLEAN", {"default": True, "label_on": "Remove Underscores", "label_off": "Keep Underscores"}),
                "remove_duplicates": ("BOOLEAN", {"default": True, "label_on": "Remove Duplicates", "label_off": "Keep Duplicates"}),
                "exclude_tags": ("STRING", {"multiline": True, "placeholder": "Enter tags to exclude, separated by commas"}),
                "prefix": ("STRING", {"default": "", "placeholder": "Prefix"}),
                "suffix": ("STRING", {"default": "", "placeholder": "Suffix"}),
                "words_to_remove_from_tags": ("STRING", {"default": "", "placeholder": "Words to remove from each tag, separated by commas"}),
                "words_to_exclude_in_tags": ("STRING", {"default": "", "placeholder": "Exclude tags containing these words, separated by commas"})
            },
            "hidden": {}
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("processed_tags",)
    FUNCTION = "process_tags"
    CATEGORY = "NBA"

    def process_tags(self, tags, clean_whitespace=True, clean_underscore=True, remove_duplicates=True, exclude_tags="", prefix="", suffix="", words_to_remove_from_tags="", words_to_exclude_in_tags=""):
        # Decapitalize, replace periods with commas, and sanitize prefix and suffix
        tags = re.sub(r'\.', ', ', tags)  # Replace periods with commas
        prefix = prefix.strip(',')
        suffix = suffix.strip(',')
        tags = tags.lower()

        # Add prefix and suffix to the tags
        tags = f"{prefix},{tags},{suffix}" if prefix or suffix else tags

        # Normalize spaces and commas
        tags = re.sub(r'\s*,\s*', ', ', tags)  # Normalize commas and spaces around them

        # Remove specified words/phrases
        words_to_remove = sorted(words_to_remove_from_tags.split(','), key=len, reverse=True)
        for word in words_to_remove:
            word = word.strip()
            if word:
                # Escaping special characters in word for regex use and replacing word with a comma
                pattern = re.escape(word)
                tags = re.sub(f'\\b{pattern}\\b', ',', tags)

        # Remove any extra commas and spaces resulted from replacements
        tags = re.sub(r'\s*,\s*', ', ', tags)  # Normalize commas again after replacements
        tags = re.sub(r',\s*,', ',', tags)  # Remove consecutive commas
        tags = tags.strip(", ")  # Remove leading and trailing commas and spaces

        # Convert string back to a list for further processing
        tag_list = tags.split(', ')
        excluded_words_set = set(filter(None, words_to_exclude_in_tags.lower().split(',')))
        excluded_tags_set = set(filter(None, exclude_tags.lower().split(',')))
        processed_tags = []
        seen_tags = set()

        for tag in tag_list:
            if any(excluded_word in tag for excluded_word in excluded_words_set) and excluded_words_set:
                continue  # Skip tags that contain any of the excluded words
            if clean_underscore:
                tag = tag.replace("_", " ")

            if remove_duplicates:
                if tag not in seen_tags and tag not in excluded_tags_set:
                    processed_tags.append(tag)
                    seen_tags.add(tag)
            else:
                if tag not in excluded_tags_set:
                    processed_tags.append(tag)

        result_string = ", ".join(processed_tags)
        return (result_string,)
