# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Development Commands

### Dependencies
```bash
pip install -r requirements.txt
```

### Testing
This is a ComfyUI custom node package. Testing is typically done within ComfyUI by loading the nodes and verifying functionality.

## Architecture Overview

### Auto-Discovery System
The project uses an automatic node discovery system in `__init__.py:26-61`. All Python files in the `nodes/` directory are scanned for classes with `INPUT_TYPES` attributes and automatically registered as ComfyUI nodes. Node names are automatically formatted from CamelCase to "NBA [Space Separated]" format.

### Node Structure
All nodes follow the ComfyUI node convention:
- `INPUT_TYPES` (classmethod): Defines input parameters with types and constraints
- `RETURN_TYPES`: Tuple of output data types
- `RETURN_NAMES`: Tuple of output names
- `FUNCTION`: String name of the main processing method
- `CATEGORY`: Node category for organization (typically starts with "NBA/")

### Core Node Categories
- **Flow Control** (`nodes/Flow*.py`): Conditional execution, branching, state management
- **Image Processing** (`nodes/[Image|Match|Scale|Resize]*.py`): Image manipulation and sizing
- **File Management** (`nodes/[Load|Save|List]*.py`): File I/O operations with folder support
- **Hugging Face Integration** (`nodes/Hf*.py`): Integration with HF models for AI tasks
- **Utilities** (`nodes/[Any|Text|List]*.py`): Data conversion and text processing

### JavaScript Extensions
Custom UI enhancements in `js/` directory are automatically loaded. These provide:
- Dynamic widgets (`NBA_dynamicWidgets.js`)
- Advanced input controls (`LoadImageInputAdvanced.js`)
- Flow control UI (`flow-set-state.js`, `flow-bypass-state.js`)
- Drag-and-drop functionality (`olm_dragcrop.js`)

### AnyType System
Many nodes use the `AnyType` pattern (from `FlowAnyGate.py:4-11`) for universal data type compatibility, allowing flexible connections between nodes.

## Key Implementation Patterns

### Node Registration
Nodes must be placed in `nodes/` directory with proper class structure. The auto-discovery system handles registration automatically.

### Input Validation
Nodes typically include input type constraints, tooltips, and default values in `INPUT_TYPES`.

### Error Handling
Node implementations should handle exceptions gracefully and provide meaningful error messages.

### File Path Handling
Many nodes work with file paths and folders. Use `folder_paths` and `os.path` modules for cross-platform compatibility.

## Important Dependencies

### Required Libraries
- `torch>=2.0.0`: Core tensor operations
- `PIL>=9.0.0`: Image processing
- `numpy>=1.24.0`: Numerical operations
- `opencv-python>=4.5.0`: Computer vision operations
- `google-genai>=1.5.0`: Google AI integration

### ComfyUI Integration
- `folder_paths`: ComfyUI folder management
- `node_helpers`: ComfyUI utilities
- `comfy.sd`: Stable Diffusion integration

## Node Development Guidelines

### Naming Convention
- Class names should end with descriptive terms (e.g., `LoadImageInput`, `FlowAnyGate`)
- Display names automatically get "NBA " prefix
- Categories should start with "NBA/" followed by logical grouping

### File Organization
- One primary node class per file
- Helper functions and classes can be included in the same file
- Related nodes can share utility modules

### Documentation
- Include docstrings for classes and main methods
- Use `DESCRIPTION` class attribute for node tooltips
- Add tooltips to input parameters in `INPUT_TYPES`