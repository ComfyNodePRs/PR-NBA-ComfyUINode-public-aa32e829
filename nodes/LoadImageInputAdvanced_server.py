"""
Server-side functionality for LoadImageInputAdvanced node
Handles folder scanning API endpoint
"""

import os
import fnmatch
import json
from aiohttp import web
import folder_paths

def scan_folder_for_images(folder_path, file_pattern="*", recursive=True):
    """
    Scan a folder for images based on the specified criteria
    """
    file_list = []
    
    try:
        # Determine the base directory to search
        if folder_path:
            # Use custom folder path
            base_dir = folder_path
            if not os.path.exists(base_dir):
                print(f"[LoadImageInputAdvanced] Folder does not exist: {base_dir}")
                return []
            if not os.path.isdir(base_dir):
                print(f"[LoadImageInputAdvanced] Path is not a directory: {base_dir}")
                return []
        else:
            # Use ComfyUI input folder
            base_dir = folder_paths.get_input_directory()
        
        print(f"[LoadImageInputAdvanced] Scanning directory: {base_dir}")
        print(f"[LoadImageInputAdvanced] File pattern: {file_pattern}")
        print(f"[LoadImageInputAdvanced] Recursive: {recursive}")
        
        # Walk through the directory
        for root, dirs, files in os.walk(base_dir):
            # Skip subdirectories if not recursive
            if not recursive and root != base_dir:
                continue
                
            for file in files:
                # Check if file matches pattern
                if not fnmatch.fnmatch(file.lower(), file_pattern.lower()):
                    continue
                
                # Check if it's an image file
                if any(file.lower().endswith(ext) for ext in ['.png', '.jpg', '.jpeg', '.webp', '.bmp', '.tiff', '.tga']):
                    # Get full path for the file
                    full_path = os.path.join(root, file)
                    # Convert to forward slashes for consistency
                    full_path = full_path.replace("\\", "/")
                    file_list.append(full_path)
        
        print(f"[LoadImageInputAdvanced] Found {len(file_list)} images")
        return sorted(file_list)
        
    except Exception as e:
        print(f"[LoadImageInputAdvanced] Error scanning folder: {e}")
        return []

async def handle_scan_folder(request):
    """
    Handle the /NBA/scan_folder API endpoint
    """
    try:
        # Parse request body
        data = await request.json()
        folder_path = data.get('folder_path', '')
        file_pattern = data.get('file_pattern', '*')
        recursive = data.get('recursive', True)
        
        print(f"[LoadImageInputAdvanced] API request received:")
        print(f"  Folder path: {folder_path}")
        print(f"  File pattern: {file_pattern}")
        print(f"  Recursive: {recursive}")
        
        # Scan folder
        images = scan_folder_for_images(folder_path, file_pattern, recursive)
        
        # Return response
        response_data = {
            'success': True,
            'images': images,
            'count': len(images),
            'folder_path': folder_path,
            'file_pattern': file_pattern,
            'recursive': recursive
        }
        
        return web.json_response(response_data)
        
    except Exception as e:
        print(f"[LoadImageInputAdvanced] API error: {e}")
        error_response = {
            'success': False,
            'error': str(e),
            'images': [],
            'count': 0
        }
        return web.json_response(error_response, status=500)

def register_routes(app):
    """
    Register the API routes with the ComfyUI server
    """
    try:
        # Add the scan folder route
        app.router.add_post('/NBA/scan_folder', handle_scan_folder)
        print("[LoadImageInputAdvanced] API routes registered successfully")
    except Exception as e:
        print(f"[LoadImageInputAdvanced] Error registering routes: {e}")

# Export the registration function
__all__ = ['register_routes'] 