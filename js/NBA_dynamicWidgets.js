import { app } from "../../scripts/app.js";

let origProps = {};

const findWidgetByName = (node, name) => node.widgets.find((w) => w.name === name);

const doesInputWithNameExist = (node, name) => node.inputs ? node.inputs.some((input) => input.name === name) : false;

function updateNodeHeight(node) {
    node.setSize([node.size[0], node.computeSize()[1]]);
    app.canvas.dirty_canvas = true;
}

function toggleWidget(node, widget, show = false, suffix = "") {
    if (!widget || doesInputWithNameExist(node, widget.name)) return;
    
    if (!origProps[widget.name]) {
        origProps[widget.name] = { 
            origType: widget.type, 
            origComputeSize: widget.computeSize, 
            origComputedHeight: widget.computedHeight 
        };
    }
    
    const origSize = node.size;

    widget.type = show ? origProps[widget.name].origType : "NBA_hidden" + suffix;
    widget.computeSize = show ? origProps[widget.name].origComputeSize : () => [0, -4];
    widget.computedHeight = show ? origProps[widget.name].origComputedHeight : 0;

    widget.linkedWidgets?.forEach(w => toggleWidget(node, w, show, ":" + widget.name));

    const height = show ? Math.max(node.computeSize()[1], origSize[1]) : node.size[1];
    node.setSize([node.size[0], height]);
    app.canvas.dirty_canvas = true;
}

function widgetLogic(node, widget) {
    switch (widget.name) {
        case 'image_output':
            if (['Hide', 'Preview'].includes(widget.value)) {
                toggleWidget(node, findWidgetByName(node, 'save_prefix'));
                toggleWidget(node, findWidgetByName(node, 'prefix_sub'));
                toggleWidget(node, findWidgetByName(node, 'output_path'));
                toggleWidget(node, findWidgetByName(node, 'embed_workflow'));
                toggleWidget(node, findWidgetByName(node, 'number_padding'));
                toggleWidget(node, findWidgetByName(node, 'overwrite_existing'));
                toggleWidget(node, findWidgetByName(node, 'file_type'));
            } else if (['Save', 'Hide/Save'].includes(widget.value)) {
                toggleWidget(node, findWidgetByName(node, 'save_prefix'), true);
                toggleWidget(node, findWidgetByName(node, 'prefix_sub'), true);
                toggleWidget(node, findWidgetByName(node, 'output_path'), true);
                toggleWidget(node, findWidgetByName(node, 'number_padding'), true);
                toggleWidget(node, findWidgetByName(node, 'overwrite_existing'), true);
                toggleWidget(node, findWidgetByName(node, 'file_type'), true);
                
                const fileTypeValue = findWidgetByName(node, 'file_type')?.value;
                if (['png', 'webp'].includes(fileTypeValue)) {
                    toggleWidget(node, findWidgetByName(node, 'embed_workflow'), true);
                } else {
                    toggleWidget(node, findWidgetByName(node, 'embed_workflow'));
                }
            }
            break;

        case 'file_type':
            const imageOutputValue = findWidgetByName(node, 'image_output')?.value;
            if (['png', 'webp'].includes(widget.value) && ['Save', 'Hide/Save'].includes(imageOutputValue)) {
                toggleWidget(node, findWidgetByName(node, 'embed_workflow'), true);
            } else {
                toggleWidget(node, findWidgetByName(node, 'embed_workflow'));
            }
            break;

        case 'prefix_sub':
            // Add visual feedback for prefix_sub
            if (widget.value && widget.value.trim() !== '') {
                widget.options = widget.options || {};
                widget.options.multiline = false;
                widget.options.placeholder = "Additional text after prefix";
            }
            break;
    }
}

const getSetWidgets = ['image_output', 'file_type', 'prefix_sub'];
const getSetTitles = ["NBA Image Output"];

function getSetters(node) {
    if (node.widgets) {
        for (const w of node.widgets) {
            if (getSetWidgets.includes(w.name)) {
                widgetLogic(node, w);
                let widgetValue = w.value;

                // Define getters and setters for widget values
                Object.defineProperty(w, 'value', {
                    get() {
                        return widgetValue;
                    },
                    set(newVal) {
                        if (newVal !== widgetValue) {
                            widgetValue = newVal;
                            widgetLogic(node, w);
                        }
                    }
                });
            }
        }
    }
}

// Add tooltips and help text
function addHelpText(node) {
    if (node.constructor.title === "NBA Image Output") {
        const widgets = node.widgets || [];
        
        widgets.forEach(widget => {
            switch (widget.name) {
                case 'prefix_sub':
                    widget.options = widget.options || {};
                    widget.options.tooltip = "Additional text added after the main prefix (e.g., version, timestamp, model name)";
                    break;
                case 'save_prefix':
                    widget.options = widget.options || {};
                    widget.options.tooltip = "Base filename prefix. Supports date formatting (%date:yyyy-MM-dd%) and variable substitution (%model%, %width%, %height%)";
                    break;
                case 'image_output':
                    widget.options = widget.options || {};
                    widget.options.tooltip = "Hide: Pass through only, Preview: Show in UI, Save: Save to disk + UI, Hide/Save: Save to disk only";
                    break;
                case 'embed_workflow':
                    widget.options = widget.options || {};
                    widget.options.tooltip = "Embed ComfyUI workflow metadata in PNG/WebP files for easy sharing";
                    break;
            }
        });
    }
}

// Enhanced validation
function validateInputs(node) {
    if (node.constructor.title === "NBA Image Output") {
        const savePrefix = findWidgetByName(node, 'save_prefix');
        const prefixSub = findWidgetByName(node, 'prefix_sub');
        const outputPath = findWidgetByName(node, 'output_path');
        
        // Validate prefix length
        if (savePrefix && prefixSub) {
            const totalLength = savePrefix.value.length + prefixSub.value.length;
            if (totalLength > 200) {
                console.warn("NBA Image Output: Combined prefix length is very long, may cause issues");
            }
        }
        
        // Validate characters in prefix_sub
        if (prefixSub && prefixSub.value) {
            const invalidChars = /[<>:"/\\|?*]/;
            if (invalidChars.test(prefixSub.value)) {
                console.warn("NBA Image Output: prefix_sub contains invalid characters");
            }
        }
        
        // Validate output path
        if (outputPath && outputPath.value) {
            if (outputPath.value.includes('..')) {
                console.warn("NBA Image Output: output_path contains relative path references");
            }
        }
    }
}

app.registerExtension({
    name: "NBA.dynamicWidgets",
    
    nodeCreated(node) {
        const nodeTitle = node.constructor.title;
        if (getSetTitles.includes(nodeTitle)) {
            getSetters(node);
            addHelpText(node);
            
            // Add validation on input change
            if (node.widgets) {
                node.widgets.forEach(widget => {
                    const originalCallback = widget.callback;
                    widget.callback = function(value) {
                        if (originalCallback) {
                            originalCallback.call(this, value);
                        }
                        validateInputs(node);
                    };
                });
            }
        }
    },
    
    // Add custom context menu items
    getExtraMenuOptions(_, options) {
        const node = this;
        if (node.constructor.title === "NBA Image Output") {
            options.push({
                content: "NBA Image Output Help",
                callback: () => {
                    const helpText = `
NBA Image Output Node Help:

prefix_sub: Additional text after main prefix
- Example: save_prefix="MyProject", prefix_sub="v2" → "MyProject_v2_001.png"

Date Formatting:
- %date:yyyy-MM-dd% → 2024-01-15
- %date:HHmmss% → 143022

Variable Substitution:
- %model% → Model name
- %width% → Image width
- %height% → Image height

File Types:
- PNG/WebP: Support workflow embedding
- JPG/JPEG: No workflow support
- TIFF/TIF/BMP: Basic format support

Output Modes:
- Hide: Pass through only
- Preview: Show in UI only
- Save: Save + show in UI
- Hide/Save: Save only (best for batch)
                    `;
                    alert(helpText);
                }
            });
        }
    }
});

// Export for potential use by other extensions
export { toggleWidget, widgetLogic, findWidgetByName }; 