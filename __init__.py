import os
import importlib
import inspect
import re
from typing import Dict, Any, Type

# Basic imports needed
import torch
import numpy as np
import comfy.sd
import nodes
from PIL import Image

def format_node_name(name: str) -> str:
    """Format node name: CamelCase -> Space separated, remove Node suffix, add NBA prefix"""
    # Remove 'Node' suffix if present
    if name.endswith('Node'):
        name = name[:-4]
    
    # Add spaces between camelCase words
    name = re.sub(r'(?<!^)(?=[A-Z])', ' ', name)
    
    # Add NBA prefix
    return f"NBA {name}"

def auto_discover_nodes() -> tuple[Dict[str, Any], Dict[str, str]]:
    """Automatically discover and register all node classes"""
    
    # Mapping dictionaries
    NODE_CLASS_MAPPINGS = {}
    NODE_DISPLAY_NAME_MAPPINGS = {}
    
    # Get nodes directory
    current_dir = os.path.dirname(os.path.abspath(__file__))
    nodes_dir = os.path.join(current_dir, 'nodes')
    
    # Scan for .py files in nodes directory
    for file in os.listdir(nodes_dir):
        if file.endswith('.py') and not file.startswith('__'):
            module_name = file[:-3]  # Remove .py
            
            try:
                # Import module from nodes subdirectory
                module = importlib.import_module(f'.nodes.{module_name}', package=__package__)
                
                # Find classes in module
                for name, obj in inspect.getmembers(module):
                    # Check if it's a class and has INPUT_TYPES
                    if inspect.isclass(obj) and hasattr(obj, 'INPUT_TYPES'):
                        # Register class
                        node_key = name
                        NODE_CLASS_MAPPINGS[node_key] = obj
                        
                        # Format display name
                        display_name = format_node_name(name)
                        NODE_DISPLAY_NAME_MAPPINGS[node_key] = display_name
                        
            except Exception as e:
                print(f"Failed to load module {module_name}: {e}")
                
    return NODE_CLASS_MAPPINGS, NODE_DISPLAY_NAME_MAPPINGS

# Generate mappings
NODE_CLASS_MAPPINGS, NODE_DISPLAY_NAME_MAPPINGS = auto_discover_nodes()

WEB_DIRECTORY = "js"

# Export
__all__ = ['NODE_CLASS_MAPPINGS', 'NODE_DISPLAY_NAME_MAPPINGS', 'WEB_DIRECTORY']
