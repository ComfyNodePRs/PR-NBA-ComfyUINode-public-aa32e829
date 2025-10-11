# NBA ComfyUI Image Output Node

An enhanced image output node for ComfyUI with advanced prefix and naming functionality, extracted and improved from the ComfyUI_tinyterraNodes package.

## Features

- **Enhanced Prefix Support**: New `prefix_sub` parameter for adding additional text after the main prefix
- **Flexible File Naming**: Support for date formatting, input variables, and custom naming patterns
- **Multiple Output Modes**: Hide, Preview, Save, or Hide/Save options
- **Workflow Embedding**: Embed ComfyUI workflow metadata in PNG and WebP files
- **Custom Output Paths**: Specify custom output directories with variable substitution
- **File Type Support**: PNG, JPG, JPEG, TIFF, TIF, WebP, BMP
- **Number Padding**: Configurable padding for sequential file numbering
- **Overwrite Protection**: Optional file overwrite prevention

## Installation

1. Place the `NBA_ImageOutput.py` and `__init__.py` files in your ComfyUI custom nodes directory:
   ```
   ComfyUI/custom_nodes/NBA.ComfyUINode/
   ```

2. Restart ComfyUI to load the new node

## Node Parameters

### Required Parameters

- **image**: The input image tensor to save
- **image_output**: Output behavior
  - `Hide`: Don't show in UI, just pass through
  - `Preview`: Show in UI preview only
  - `Save`: Save to disk and show in UI
  - `Hide/Save`: Save to disk without showing in UI
- **output_path**: Directory path where images will be saved
- **save_prefix**: Base filename prefix (default: "NBA_ComfyUI")
- **prefix_sub**: Additional text added after the main prefix (NEW FEATURE)
- **number_padding**: Number of digits for sequential numbering (None, 2-9)
- **file_type**: Output file format (png, jpg, jpeg, tiff, tif, webp, bmp)
- **overwrite_existing**: Whether to overwrite existing files
- **embed_workflow**: Embed ComfyUI workflow metadata (PNG/WebP only)

## prefix_sub Parameter

The `prefix_sub` parameter is a new feature that allows you to add additional text after the main `save_prefix`. This is useful for:

- Adding timestamps or dates
- Including model names or settings
- Creating organized filename schemes
- Adding custom tags or identifiers

### Example Usage

```
save_prefix = "MyProject"
prefix_sub = "v2_experimental"
```

This would create filenames like:
- `MyProject_v2_experimental_00001.png`
- `MyProject_v2_experimental_00002.png`

## Advanced Naming Features

### Date Formatting

Use date formatting patterns in your prefix:
- `%date:yyyy-MM-dd%` → `2024-01-15`
- `%date:yyyyMMdd_HHmmss%` → `20240115_143022`

### Input Variable Substitution

Reference input values from your workflow:
- `%positive%` → Includes positive prompt text
- `%model%` → Includes model name
- `%width%` → Image width
- `%height%` → Image height

### Complete Example

```
save_prefix = "Generated_%date:yyyy-MM-dd%"
prefix_sub = "model_%model%"
```

Results in: `Generated_2024-01-15_model_myModel_00001.png`

## Output Modes

### Preview Mode
- Shows image in ComfyUI interface
- Temporary files only
- Useful for testing and development

### Save Mode
- Saves to specified output directory
- Shows in ComfyUI interface
- Permanent storage

### Hide/Save Mode
- Saves to disk without showing in UI
- Useful for batch processing
- Improves performance for large workflows

### Hide Mode
- Pass-through only
- No saving or preview
- Minimal overhead

## File Organization

The node supports:
- **Subfolders**: Create directory structures in filenames
- **Variable Substitution**: Use workflow inputs in paths
- **Date-based Organization**: Automatic date folder creation
- **Custom Padding**: Control number formatting

## Workflow Integration

When `embed_workflow` is enabled (PNG/WebP only):
- Complete workflow JSON embedded in file metadata
- Prompt information preserved
- Easy workflow sharing and reconstruction

## Error Handling

The node includes robust error handling for:
- Invalid file paths
- Missing directories (auto-creation)
- File permission issues
- Unsupported file formats

## Performance Considerations

- **Hide/Save mode**: Best for batch processing
- **Preview mode**: Good for development
- **Workflow embedding**: Slight performance impact
- **Large images**: May require more memory

## Compatibility

- ComfyUI 1.0+
- Python 3.8+
- PIL/Pillow library
- Standard ComfyUI dependencies

## Migration from ttN_imageOUPUT

If you're migrating from tinyterraNodes:

1. Replace `ttN_imageOUPUT` with `NBA_ImageOutput`
2. Add `prefix_sub` parameter (can be empty string)
3. Update any custom scripts referencing the old node

## Examples

### Basic Usage
```python
# Simple image saving
save_prefix = "test_image"
prefix_sub = ""
image_output = "Save"
```

### Advanced Naming
```python
# Complex naming with date and model
save_prefix = "art_%date:yyyy-MM-dd%"
prefix_sub = "style_%model%_seed_%seed%"
output_path = "/my/custom/path/%date:yyyy%/%date:MM%"
```

### Batch Processing
```python
# Efficient batch saving
image_output = "Hide/Save"
save_prefix = "batch_process"
prefix_sub = "run_%date:HHmmss%"
embed_workflow = False  # Faster for batch
```

## Troubleshooting

### Common Issues

1. **Files not saving**: Check output_path permissions
2. **Filename too long**: Reduce prefix/prefix_sub length
3. **Special characters**: Use only alphanumeric, underscore, dash
4. **Workflow not embedding**: Ensure PNG/WebP format

### Debug Tips

1. Check ComfyUI console for error messages
2. Verify file permissions in output directory
3. Test with simple prefix/prefix_sub first
4. Use Preview mode for testing

## Support

For issues, questions, or feature requests, please refer to the ComfyUI custom nodes documentation or create an issue in the repository.

## License

This code is based on the ComfyUI_tinyterraNodes package and follows the same licensing terms. 