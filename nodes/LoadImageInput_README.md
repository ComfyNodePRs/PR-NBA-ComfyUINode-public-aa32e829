# LoadImageInput Nodes

This package provides three different nodes for loading images from the input folder with subfolder support:

## 1. LoadImageInput

**Basic input folder image loader with refresh capability**

- **Category**: `NBA/Image`
- **Description**: Load an image from the input folder with subfolder support. When the refresh button is clicked, the node will update the image list and automatically select the first image, allowing for easy iteration.
- **Features**:
  - Uses ComfyUI's built-in input folder browser
  - Supports refresh button to update image list
  - Automatically selects first image after refresh
  - Handles alpha channels for masks
  - Supports multiple image formats (PNG, JPG, JPEG, WebP, BMP, TIFF, TGA)

**Inputs**:
- `image` (COMBO): Image selection with upload capability and refresh button

**Outputs**:
- `image` (IMAGE): Loaded image tensor
- `mask` (MASK): Alpha mask (if available)
- `img_name` (STRING): Image filename

## 2. LoadImageInputSubfolders

**Explicit subfolder scanning with dropdown list**

- **Category**: `NBA/Image`
- **Description**: Load an image from the input folder with subfolder support. Scans all subdirectories and provides a dropdown with all available images including their subfolder paths.
- **Features**:
  - Scans all subdirectories in input folder
  - Shows full relative paths in dropdown (e.g., "subfolder1/subfolder2/image.jpg")
  - Supports image upload
  - Handles alpha channels for masks
  - Supports multiple image formats

**Inputs**:
- `image` (COMBO): Dropdown list of all images in input folder and subfolders

**Outputs**:
- `image` (IMAGE): Loaded image tensor
- `mask` (MASK): Alpha mask (if available)
- `img_name` (STRING): Image filename with path

## 3. LoadImageInputAdvanced

**Flexible image loading from any folder path with refresh capability**

- **Category**: `NBA/Image`
- **Description**: Flexible image loading from any folder path with refresh capability, file pattern filtering, and recursive search options.
- **Features**:
  - Specify any local folder path to load images from
  - File pattern filtering (e.g., "*.jpg", "IMG_*")
  - Recursive search toggle
  - **Custom refresh button** with real-time folder scanning
  - **Debug functionality** with console logging
  - Falls back to ComfyUI input folder if no path specified
  - Handles alpha channels for masks
  - Supports multiple image formats

**Inputs**:
- `folder_path` (STRING): Full path to folder containing images (e.g., "C:/Users/username/Pictures" or leave empty for input folder)
- `file_pattern` (STRING): File pattern to filter images (e.g., "*.jpg", "IMG_*", etc.)
- `recursive` (BOOLEAN): Search subfolders recursively
- `image` (COMBO): Select an image from the folder with refresh button

**Outputs**:
- `image` (IMAGE): Loaded image tensor
- `mask` (MASK): Alpha mask (if available)
- `img_name` (STRING): Image filename with full path

## Technical Implementation

### LoadImageInputAdvanced Architecture

The `LoadImageInputAdvanced` node uses a custom JavaScript frontend and Python backend to provide real-time folder scanning:

#### Frontend (JavaScript)
- **File**: `js/LoadImageInputAdvanced.js`
- **Features**:
  - Custom refresh button with loading states
  - Real-time folder scanning via API calls
  - Debug logging to browser console
  - Dynamic image list updates
  - Widget state management

#### Backend (Python)
- **File**: `nodes/LoadImageInputAdvanced_server.py`
- **Features**:
  - REST API endpoint: `/NBA/scan_folder`
  - Folder scanning with pattern matching
  - Recursive directory traversal
  - Error handling and logging
  - Cross-platform path handling

#### Server Integration
- **File**: `__init__.py`
- **Features**:
  - Automatic route registration
  - Server startup integration
  - Error handling for route registration

## Usage Examples

### Basic Usage (LoadImageInput)
```
1. Add LoadImageInput node to your workflow
2. Click the refresh button to update the image list
3. Select an image from the dropdown
4. Connect the outputs to other nodes
```

### Subfolder Scanning (LoadImageInputSubfolders)
```
1. Add LoadImageInputSubfolders node to your workflow
2. The dropdown will show all images from input folder and subfolders
3. Select an image (paths will show like "subfolder1/image.jpg")
4. Connect the outputs to other nodes
```

### Custom Folder Path (LoadImageInputAdvanced)
```
1. Add LoadImageInputAdvanced node to your workflow
2. Set folder_path to "C:/Users/username/Pictures" (or any folder path)
3. Set file_pattern to "*.jpg" to only show JPG files (optional)
4. Enable recursive to search subfolders (optional)
5. Click the refresh button to scan the folder and update the image list
6. Select an image from the filtered list
7. Connect the outputs to other nodes
```

## Debug Features

### Console Logging
The `LoadImageInputAdvanced` node provides extensive debug logging:

**Browser Console (F12):**
- Folder scanning progress
- API request/response details
- Widget state changes
- Error messages

**ComfyUI Console:**
- Server-side folder scanning
- API endpoint requests
- File discovery results
- Error handling

### Testing
Run the test script to verify functionality:
```bash
python test_loadimage_advanced.py
```

## File Format Support

All nodes support the following image formats:
- PNG (with alpha channel support)
- JPG/JPEG
- WebP
- BMP
- TIFF
- TGA

## Alpha Channel Handling

All nodes automatically detect and handle alpha channels:
- If an image has an alpha channel, it will be extracted as a mask
- The mask is inverted (1 - alpha) to match ComfyUI conventions
- If no alpha channel is present, a zero mask is returned

## Installation

These nodes are part of the NBA.ComfyUINode package and will be automatically discovered and registered when ComfyUI starts.

## Notes

- The `LoadImageInput` node uses ComfyUI's built-in file browser system
- The `LoadImageInputSubfolders` node scans directories at startup
- The `LoadImageInputAdvanced` node provides the most flexibility for loading from any folder path
- All nodes include proper error handling and validation
- File paths are normalized to use forward slashes for cross-platform compatibility
- The `LoadImageInputAdvanced` node can access any local folder on your system
- **New**: Custom JavaScript refresh functionality with real-time folder scanning
- **New**: Server-side API endpoint for folder scanning
- **New**: Debug logging for troubleshooting 