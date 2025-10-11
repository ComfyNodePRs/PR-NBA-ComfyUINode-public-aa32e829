import { app } from "../../scripts/app.js";

const inactiveColor = "#444444";

const findWidgetByName = (node, name) => {
    return node.widgets ? node.widgets.find((w) => w.name === name) : null;
};

const doesInputWithNameExist = (node, name) => {
    return node.inputs ? node.inputs.some((input) => input.name === name) : false;
};

const HIDDEN_TAG = "tschide";

let origProps = {};

// Toggle Widget + change size
function toggleWidget(node, widget, show = false, suffix = "") {
    if (!widget || doesInputWithNameExist(node, widget.name)) return;

    // Store the original properties of the widget if not already stored
    if (!origProps[widget.name]) {
        origProps[widget.name] = { origType: widget.type, origComputeSize: widget.computeSize };
    }

    // Set the widget type and computeSize based on the show flag
    widget.type = show ? origProps[widget.name].origType : HIDDEN_TAG + suffix;
    widget.computeSize = show ? origProps[widget.name].origComputeSize : () => [0, -4];

    // Recursively handle linked widgets if they exist
    widget.linkedWidgets?.forEach(w => toggleWidget(node, w, show, ":" + widget.name));

    // Calculate the new height for the node based on its computeSize method
    const newHeight = node.computeSize()[1];
    node.setSize([node.size[0], newHeight]);
}

app.registerExtension({
    name: "NBA.ImageOutputAdv",
    nodeCreated(node) {
        if (node.comfyClass == "ImageOutputAdv") {
            node.bgcolor = inactiveColor;
            node.color = inactiveColor;
            // Hide the save_trigger widget
            toggleWidget(node, findWidgetByName(node, "save_trigger"), false);
            // Add the save button
            node.addWidget("button", "💾 Save Image", "", () => {
                const saveTriggerWidget = findWidgetByName(node, "save_trigger");
                saveTriggerWidget.value = (saveTriggerWidget.value + 1) % 1000;
                app.queuePrompt(0, 1);
            });
        }
        if (node.comfyClass == "ImageChecker") {
            node.bgcolor = inactiveColor;
            node.color = inactiveColor;
            // Hide the pass_trigger widget
            toggleWidget(node, findWidgetByName(node, "pass_trigger"), false);
            // Add the pass button
            node.addWidget("button", "✔️ Pass", "", () => {
                const passTriggerWidget = findWidgetByName(node, "pass_trigger");
                passTriggerWidget.value = (passTriggerWidget.value + 1) % 1000;
                app.queuePrompt(0, 1);
            });
        }
    },
}); 