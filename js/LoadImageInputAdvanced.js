import { app } from "../../scripts/app.js";

// Store the current folder path and settings for each node instance
const nodeStates = new Map();

// Function to scan folder and return image list
async function scanFolderForImages(folderPath, filePattern, recursive) {
    try {
        console.log(`[LoadImageInputAdvanced] Scanning folder: ${folderPath}`);
        console.log(`[LoadImageInputAdvanced] File pattern: ${filePattern}`);
        console.log(`[LoadImageInputAdvanced] Recursive: ${recursive}`);
        
        // If no custom folder path, use ComfyUI's native input folder
        if (!folderPath || folderPath.trim() === '') {
            console.log('[LoadImageInputAdvanced] Using ComfyUI input folder');
            return []; // Let ComfyUI handle this natively
        }
        
        // For custom folder paths, we need to use a different approach
        // Since we can't make direct file system calls from JavaScript,
        // we'll use ComfyUI's file upload functionality
        console.log('[LoadImageInputAdvanced] Custom folder path detected - using file upload approach');
        return [];
        
    } catch (error) {
        console.error('[LoadImageInputAdvanced] Error scanning folder:', error);
        return [];
    }
}

// Function to update the image combo widget
function updateImageCombo(node, images) {
    const imageWidget = node.widgets.find(w => w.name === 'image');
    if (imageWidget) {
        // Update the options
        imageWidget.options.values = images;
        imageWidget.options.values.unshift(''); // Add empty option
        
        // Set to first image if available
        if (images.length > 0) {
            imageWidget.value = images[0];
        } else {
            imageWidget.value = '';
        }
        
        // Trigger widget update
        imageWidget.callback(imageWidget.value);
        
        console.log(`[LoadImageInputAdvanced] Updated image combo with ${images.length} images`);
    }
}

// Function to handle refresh button click
async function handleRefresh(node) {
    const folderPathWidget = node.widgets.find(w => w.name === 'folder_path');
    const filePatternWidget = node.widgets.find(w => w.name === 'file_pattern');
    const recursiveWidget = node.widgets.find(w => w.name === 'recursive');
    
    if (!folderPathWidget || !filePatternWidget || !recursiveWidget) {
        console.error('[LoadImageInputAdvanced] Required widgets not found');
        return;
    }
    
    const folderPath = folderPathWidget.value;
    const filePattern = filePatternWidget.value;
    const recursive = recursiveWidget.value;
    
    console.log(`[LoadImageInputAdvanced] Refreshing with settings:`, {
        folderPath,
        filePattern,
        recursive
    });
    
    // Show loading state
    const imageWidget = node.widgets.find(w => w.name === 'image');
    if (imageWidget) {
        imageWidget.options.values = ['Loading...'];
        imageWidget.value = 'Loading...';
        imageWidget.callback(imageWidget.value);
    }
    
    // Scan folder
    const images = await scanFolderForImages(folderPath, filePattern, recursive);
    
    // Update the combo widget
    updateImageCombo(node, images);
    
    // Store state for this node
    nodeStates.set(node.id, {
        folderPath,
        filePattern,
        recursive,
        images
    });
}

app.registerExtension({
    name: "NBA.LoadImageInputAdvanced",
    
    async beforeRegisterNodeDef(nodeType, nodeData, app) {
        if (nodeType.comfyClass === "LoadImageInputAdvanced") {
            // Add custom refresh functionality
            const onNodeCreated = nodeType.prototype.onNodeCreated;
            nodeType.prototype.onNodeCreated = function () {
                const result = onNodeCreated ? onNodeCreated.apply(this, arguments) : undefined;
                
                // Find the image widget and add refresh functionality
                const imageWidget = this.widgets.find(w => w.name === 'image');
                if (imageWidget) {
                    // Add refresh button next to the image widget
                    this.addWidget("button", "🔄 Refresh", "", () => {
                        handleRefresh(this);
                    });
                    
                    // Add debug info widget
                    this.addWidget("text", "Debug Info", "", () => {});
                    
                    console.log('[LoadImageInputAdvanced] Node created with refresh functionality');
                }
                
                return result;
            };
        }
    },
    
    nodeCreated(node) {
        if (node.comfyClass === "LoadImageInputAdvanced") {
            console.log('[LoadImageInputAdvanced] Node created:', node.id);
            
            // Initialize node state
            nodeStates.set(node.id, {
                folderPath: '',
                filePattern: '*',
                recursive: true,
                images: []
            });
            
            // Add widget change listeners
            const folderPathWidget = node.widgets.find(w => w.name === 'folder_path');
            const filePatternWidget = node.widgets.find(w => w.name === 'file_pattern');
            const recursiveWidget = node.widgets.find(w => w.name === 'recursive');
            
            if (folderPathWidget) {
                folderPathWidget.callback = (value) => {
                    console.log(`[LoadImageInputAdvanced] Folder path changed to: ${value}`);
                    const state = nodeStates.get(node.id);
                    if (state) {
                        state.folderPath = value;
                        // Auto-refresh when folder path changes
                        if (value && value.trim() !== '') {
                            setTimeout(() => handleRefresh(node), 100);
                        }
                    }
                };
            }
            
            if (filePatternWidget) {
                filePatternWidget.callback = (value) => {
                    console.log(`[LoadImageInputAdvanced] File pattern changed to: ${value}`);
                    const state = nodeStates.get(node.id);
                    if (state) {
                        state.filePattern = value;
                    }
                };
            }
            
            if (recursiveWidget) {
                recursiveWidget.callback = (value) => {
                    console.log(`[LoadImageInputAdvanced] Recursive changed to: ${value}`);
                    const state = nodeStates.get(node.id);
                    if (state) {
                        state.recursive = value;
                    }
                };
            }
        }
    },
    
    async setup() {
        console.log('[LoadImageInputAdvanced] Extension loaded - hybrid approach for custom folders');
    }
}); 