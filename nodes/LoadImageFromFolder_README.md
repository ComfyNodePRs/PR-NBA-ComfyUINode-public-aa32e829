# NBA Load Image From Folder Nodes

Enhanced image loading nodes for ComfyUI that allow you to load images from custom folder paths instead of being restricted to the default ComfyUI directories.

## Features

### LoadImageFromFolder (Basic)
- **Custom folder path**: Specify any local folder path to load images from
- **Image selection**: Browse and select images from the specified folder
- **Refresh capability**: Toggle refresh to update the image list
- **Full compatibility**: Returns IMAGE and MASK outputs like the standard LoadImage node

### LoadImageFromFolderAdvanced (Advanced)
- **All basic features** from LoadImageFromFolder
- **Recursive search**: Search through subfolders recursively
- **File pattern filtering**: Use patterns like `*.jpg`, `IMG_*`, etc. to filter images
- **Enhanced flexibility**: More control over image discovery

## Node Inputs

### LoadImageFromFolder
- **folder_path** (STRING, required): Local folder path to load images from
  - Example: `C:/Users/username/Pictures`
  - Example: `/home/user/images`
- **image** (COMBO, required): Select an image from the specified folder
- **refresh** (BOOLEAN, optional): Toggle to refresh the image list from the folder

### LoadImageFromFolderAdvanced
- **folder_path** (STRING, required): Local folder path to load images from
- **image** (COMBO, required): Select an image from the specified folder
- **refresh** (BOOLEAN, optional): Toggle to refresh the image list from the folder
- **recursive** (BOOLEAN, optional): Search subfolders recursively
- **file_pattern** (STRING, optional): File pattern to filter images (default: "*")

## Node Outputs
- **image** (IMAGE): The loaded image as a tensor
- **mask** (MASK): Alpha channel mask if available, or zeros if not

## Usage Examples

### Basic Usage
1. Add the "NBA Load Image From Folder" node to your workflow
2. Enter your folder path in the `folder_path` field:
   - Windows: `C:\Users\username\Pictures`
   - Mac/Linux: `/home/user/images`
3. Select an image from the dropdown
4. Connect the IMAGE output to other nodes

### Advanced Usage
1. Add the "NBA Load Image From Folder (Advanced)" node
2. Set your folder path
3. Enable `recursive` to search subfolders
4. Use `file_pattern` to filter files:
   - `*.jpg` - Only JPEG files
   - `IMG_*` - Files starting with "IMG_"
   - `*_processed.*` - Files ending with "_processed"

## Supported Image Formats
- PNG (.png)
- JPEG (.jpg, .jpeg)
- BMP (.bmp)
- TIFF (.tiff, .tif)
- WebP (.webp)
- GIF (.gif)

## Error Handling
- Validates folder path existence
- Checks if path is a directory
- Validates image file existence
- Provides descriptive error messages

## Comparison with Standard LoadImage

| Feature | LoadImage | LoadImageFromFolder | LoadImageFromFolderAdvanced |
|---------|-----------|-------------------|---------------------------|
| Fixed directory | ✓ (input folder only) | ✗ (custom path) | ✗ (custom path) |
| Custom folder path | ✗ | ✓ | ✓ |
| Recursive search | ✗ | ✗ | ✓ |
| File pattern filtering | ✗ | ✗ | ✓ |
| Refresh capability | ✗ | ✓ | ✓ |

## Installation
1. Place the files in your ComfyUI custom nodes directory
2. Restart ComfyUI
3. Find the nodes in the **NBA/Image/Loaders** category

## Category
**NBA/Image/Loaders**

## Benefits
- **Flexibility**: Load images from any folder on your system
- **Organization**: Keep your images organized in custom folders
- **Workflow efficiency**: No need to copy images to ComfyUI's input folder
- **Pattern matching**: Filter images by filename patterns
- **Recursive search**: Find images in nested folder structures

## Use Cases
- **Photo editing workflows**: Load images directly from your photo library
- **Batch processing**: Process images from organized folder structures
- **Project organization**: Keep images in project-specific folders
- **Asset management**: Load images from asset libraries
- **Development**: Load test images from various locations

## Node Names
- `LoadImageFromFolder`: Basic version
- `LoadImageFromFolderAdvanced`: Advanced version with filtering

## Display Names
- "NBA Load Image From Folder"
- "NBA Load Image From Folder (Advanced)" 