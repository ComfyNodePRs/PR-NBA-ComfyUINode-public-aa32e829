# JoyCaption V2 Nodes - Comparison & Usage Guide

This document explains the differences between the JoyCaption node versions and helps you choose the right one for your needs.

## Available Nodes

### 1. HfJoyCaption.py (Original)
- **Model**: `fancyfeast/joy-caption-alpha-two`
- **Connection**: Gradio Client to Hugging Face Space
- **Status**: Legacy version

### 2. HfJoyCaptionV2.py (New - Recommended)
- **Model**: `fancyfeast/joy-caption-beta-one`  
- **Connection**: Gradio Client to Hugging Face Space
- **Status**: Latest version with enhanced features

### 3. HfJoyCaptionV2Alt.py (Alternative)
- **Model**: `fancyfeast/llama-joycaption-beta-one-hf-llava`
- **Connection**: Direct transformers library usage (local model)
- **Status**: For advanced users who want local processing

## Key Differences

| Feature | Original (Alpha-Two) | V2 (Beta-One Space) | V2Alt (Local Model) |
|---------|---------------------|---------------------|---------------------|
| **Model Version** | Alpha-Two | Beta-One | Beta-One |
| **Processing** | Remote (HF Space) | Remote (HF Space) | Local |
| **Internet Required** | Yes | Yes | Only for first download |
| **Memory Usage** | Low | Low | High (8GB+ VRAM) |
| **Speed** | Depends on API | Depends on API | Fast (after loading) |
| **Privacy** | Images sent to HF | Images sent to HF | Fully local |
| **Customization** | Limited | Enhanced | Full control |

## New Features in V2

### Enhanced Parameters
- **Temperature**: Controls randomness (0.1-2.0, default: 0.6)
- **Top P**: Nucleus sampling (0.1-1.0, default: 0.9) 
- **Max New Tokens**: Output length control (50-1024, default: 512)
- **System Prompt**: Customizable instruction prompt

### Improved Caption Types
- Added "Photograph" type for detailed photo analysis
- Enhanced existing types with better prompting

### Better Error Handling
- Fallback API endpoints
- Improved retry logic
- More detailed error messages
- Better cleanup of temporary files

### Advanced Options
- Extended extra options list
- Better generation parameter tracking
- Detailed status reporting

## V2Alt Specific Features

### Local Processing Benefits
- No internet dependency after model download
- Complete privacy (images never leave your system)
- Consistent performance
- Full control over generation parameters

### Memory Optimizations
- **4-bit quantization**: Reduces VRAM usage by ~75%
- **Device selection**: Auto, CUDA, or CPU
- **Smart loading**: Only loads model when needed

### Requirements
```bash
pip install transformers torch pillow
```

## Usage Recommendations

### Use **HfJoyCaptionV2.py** if:
✅ You have stable internet connection  
✅ You want the latest features without local setup  
✅ You have limited VRAM/RAM  
✅ You don't mind images being processed remotely  

### Use **HfJoyCaptionV2Alt.py** if:
✅ You prioritize privacy  
✅ You have sufficient VRAM (8GB+)  
✅ You want consistent, fast performance  
✅ You work offline frequently  

### Avoid **HfJoyCaption.py** (Original) because:
❌ Uses older Alpha-Two model  
❌ Missing new features and improvements  
❌ Less reliable error handling  

## Configuration Tips

### For V2 (Space-based)
1. Get a Hugging Face token: https://huggingface.co/settings/tokens
2. Start with default parameters
3. Adjust temperature for creativity (lower = more focused)
4. Use custom prompts for specific styles

### For V2Alt (Local)
1. First run will download ~13GB model
2. Enable 4-bit loading to reduce VRAM usage
3. Use CUDA if available for better performance
4. Consider using shorter max_new_tokens for speed

## Troubleshooting

### Common Issues

**"Invalid Hugging Face token"**
- Ensure token starts with `hf_`
- Check token permissions on Hugging Face

**"Model loading failed" (V2Alt)**
- Ensure transformers library is installed
- Check available VRAM (need 8GB+ without 4-bit)
- Try enabling 4-bit loading

**"No caption generated"**
- Try different temperature/top_p values
- Check image is valid RGB format
- Increase max_new_tokens

### Performance Tips

1. **For faster generation**: Lower max_new_tokens
2. **For better quality**: Higher temperature (0.7-0.9)
3. **For consistency**: Lower temperature (0.3-0.5)
4. **For creativity**: Higher top_p (0.95)

## Migration Guide

### From Original to V2
1. Replace node in your workflow
2. Add new parameters if desired
3. Update any custom scripts referencing old outputs

### Parameter Mapping
- Old `extra_options` → Same in V2, but extended
- Old `max_retries` → Same in V2
- Old `timeout` → Same in V2, but increased default

The new nodes are designed to be backwards compatible, so existing workflows should work with minimal changes.




