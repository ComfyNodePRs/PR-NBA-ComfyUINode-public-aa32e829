"""
Text Split by Delimiter Node
Enhanced text processing node that supports delimiter-based splitting and truncation.
Can split by characters, words, or delimiters (/, \, _, -).
Includes start position control for delimiter-based operations.
Features smart numbering pattern detection and removal.
"""

import re

class TextSplitByDelimiter:
    """
    Text processing node that supports delimiter-based splitting and truncation.
    Can process text by characters, words, or delimiters (/, \, _, -).
    Includes start position control for delimiter-based operations.
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "text": ("STRING", {"forceInput": True}),
                "truncate_by": (["characters", "words", "delimiter"], {"default": "delimiter"}),
                "truncate_direction": (["forward", "backward"], {"default": "backward"}),
                "end_at": ("INT", {"default": 2, "min": -99999999, "max": 99999999, "step": 1}),
            },
            "optional": {
                "delimiter": (["slash (/)", "backslash (\\)", "underscore (_)", "dash (-)"], {"default": "underscore (_)"}),
                "start_from": ("INT", {"default": 2, "min": 0, "max": 999, "step": 1}),
                "smart_remove_numbering": ("BOOLEAN", {"default": False}),
            }
        }
    
    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("TEXT",)
    FUNCTION = "split_text"
    CATEGORY = "NBA/Text/Operations"

    def split_text(self, text, truncate_by, truncate_direction, end_at, 
                   delimiter="slash (/)", start_from=1, smart_remove_numbering=False):
        """
        Main function that processes the text input with the specified truncation/splitting settings
        """
        # Apply smart numbering removal if enabled
        if smart_remove_numbering:
            text = self.remove_numbering_patterns(text)
        
        return (self.truncate(text, end_at, truncate_direction, truncate_by, delimiter, start_from),)

    def remove_numbering_patterns(self, text):
        """
        Smart numbering pattern detection and removal.
        Detects patterns like _001, _00000056, _005, etc. and removes them from the text.
        """
        if not text:
            return text
        
        # Pattern to match numbering sequences with common delimiters
        # Matches: _001, _00000056, _005, -001, -00000056, -005, /001, /00000056, /005, etc.
        # Excludes: longer sequences (7+ digits) and 2+ digit numbers not starting with 0
        numbering_patterns = [
            # Underscore patterns: _001, _00000056, _005 (but not _5084419 or _23)
            r'_(?:0+[0-9]{1,6}|[0-9]{1})(?=[_\-/\\]|$)',
            # Dash patterns: -001, -00000056, -005 (but not -5084419 or -23)
            r'-(?:0+[0-9]{1,6}|[0-9]{1})(?=[_\-/\\]|$)',
            # Slash patterns: /001, /00000056, /005 (but not /5084419 or /23)
            r'/(?:0+[0-9]{1,6}|[0-9]{1})(?=[_\-/\\]|$)',
            # Backslash patterns: \001, \00000056, \005 (but not \5084419 or \23)
            r'\\(?:0+[0-9]{1,6}|[0-9]{1})(?=[_\-/\\]|$)',
            # Space patterns: 001, 00000056, 005 (when preceded by space, but not 5084419 or 23)
            r'\s(?:0+[0-9]{1,6}|[0-9]{1})(?=[_\-/\\]|$)',
        ]
        
        result = text
        
        # Apply each pattern
        for pattern in numbering_patterns:
            # Remove the pattern from the text
            result = re.sub(pattern, '', result)
        
        # Clean up any double delimiters that might be left behind
        # e.g., "text__more" becomes "text_more"
        result = re.sub(r'([_\-/\\])\1+', r'\1', result)
        
        # Clean up any trailing delimiters
        result = re.sub(r'[_\-/\\]+$', '', result)
        
        # Clean up any leading delimiters (except at the very beginning if it was intentional)
        result = re.sub(r'^[_\-/\\]+', '', result)
        
        # Clean up multiple spaces
        result = re.sub(r'\s+', ' ', result).strip()
        
        return result

    def truncate(self, string, end_at, direction='forward', truncate_by='characters', delimiter="slash (/)", start_from=1):
        """
        Enhanced text processing function with delimiter support for splitting and truncation
        """
        if not string:
            return string
            
        # Validate direction
        if direction not in ['forward', 'backward']:
            print(f"Invalid direction. 'direction' must be either 'forward' or 'backward'. Using 'forward'.")
            direction = "forward"
        
        # Validate truncate_by
        if truncate_by not in ['characters', 'words', 'delimiter']:
            print(f"Invalid truncate_by. 'truncate_by' must be either 'characters', 'words', or 'delimiter'. Using 'characters'.")
            truncate_by = 'characters'
        
        # Handle character-based truncation (original functionality)
        if truncate_by == 'characters':
            chars = list(string)
            if direction == 'forward':
                start_index = max(0, min(start_from, len(chars)))
                if end_at >= 0:
                    end_index = min(len(chars) - 1, start_index + end_at)
                    selected = chars[start_index:end_index + 1]
                else:
                    selected = chars[start_index:end_at]
                return ''.join(selected)
            else:
                chars_rev = list(reversed(chars))
                s = max(0, min(start_from, len(chars_rev)))
                if end_at >= 0:
                    e = max(s, min(end_at, len(chars_rev) - 1))
                    selected_rev = chars_rev[s:e + 1]
                else:
                    selected_rev = chars_rev[s:][:end_at]
                return ''.join(reversed(selected_rev))
        
        # Handle word-based truncation (original functionality)
        elif truncate_by == 'words':
            words = string.split()
            if direction == 'forward':
                start_index = max(0, min(start_from, len(words)))
                if end_at >= 0:
                    end_index = min(len(words) - 1, start_index + end_at)
                    selected = words[start_index:end_index + 1]
                else:
                    selected = words[start_index:end_at]
                return ' '.join(selected)
            else:
                words_rev = list(reversed(words))
                s = max(0, min(start_from, len(words_rev)))
                if end_at >= 0:
                    e = max(s, min(end_at, len(words_rev) - 1))
                    selected_rev = words_rev[s:e + 1]
                else:
                    selected_rev = words_rev[s:][:end_at]
                return ' '.join(reversed(selected_rev))
        
        # Handle delimiter-based truncation (new functionality)
        elif truncate_by == 'delimiter':
            # Map delimiter names to actual characters
            delimiter_map = {
                "slash (/)": "/",
                "backslash (\\)": "\\",
                "underscore (_)": "_",
                "dash (-)": "-"
            }
            
            actual_delimiter = delimiter_map.get(delimiter, "/")
            
            # Split by delimiter
            parts = string.split(actual_delimiter)
            # If the input looks like a filename, drop the extension from the last segment
            if parts and '.' in parts[-1]:
                parts[-1] = parts[-1].rsplit('.', 1)[0]

            # Forward mode keeps zero-based indexing from the start
            if direction == 'forward':
                start_index = max(0, min(start_from, len(parts)))
                if end_at >= 0:
                    # Inclusive end index relative to the start of the array
                    end_index = min(len(parts) - 1, start_index + end_at)
                    selected_parts = parts[start_index:end_index + 1]
                else:
                    # Negative trims from the right
                    selected_parts = parts[start_index:end_at]
                return actual_delimiter.join(selected_parts)

            # Backward mode uses end-based indexing:
            # start_from=0 -> segment AFTER the last delimiter (rightmost part)
            # start_from=1 -> one to the left of that, etc.
            parts_rev = list(reversed(parts))
            s = max(0, min(start_from, len(parts_rev)))

            if end_at >= 0:
                # Inclusive end_at in backward indexing (e.g., 0..2 selects 3 items)
                e = max(s, min(end_at, len(parts_rev) - 1))
                selected_rev = parts_rev[s:e + 1]
            else:
                # Negative end_at trims from the left of the backward slice
                available_rev = parts_rev[s:]
                selected_rev = available_rev[:end_at]

            # Return in natural left-to-right order
            selected_parts = list(reversed(selected_rev))
            return actual_delimiter.join(selected_parts)
        
        return string

# Node mapping for ComfyUI
# NODE_CLASS_MAPPINGS = {
#     "TextSplitByDelimiter": TextSplitByDelimiter
# }

# NODE_DISPLAY_NAME_MAPPINGS = {
#     "TextSplitByDelimiter": "NBA Text Split By Delimiter"
# } 