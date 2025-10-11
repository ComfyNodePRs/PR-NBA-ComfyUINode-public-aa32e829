import { app } from "../../scripts/app.js";

function findWidgetByName(node, name) {
    return node.widgets.find(w => w.name === name);
}

function toggleWidget(node, widget, show = false) {
    if (!widget) return;
    widget.type = show ? widget.origType : "hidden";
    widget.computeSize = show ? widget.origComputeSize : () => [0, -4];
    widget.linkedWidgets?.forEach(w => toggleWidget(node, w, show));
}

app.registerExtension({
    name: "NBA.AnyChecker",
    nodeCreated(node) {
        if (node.comfyClass === "AnyChecker") {
            const passTriggerWidget = findWidgetByName(node, "pass_trigger");

            // Only hide the pass_trigger widget, keep mode visible
            if (passTriggerWidget) {
                passTriggerWidget.origType = passTriggerWidget.type;
                toggleWidget(node, passTriggerWidget, false);
            }
            
            node.addWidget("button", "✔️ Pass", "", () => {
                if (passTriggerWidget) {
                    passTriggerWidget.value = (passTriggerWidget.value + 1) % 1000;
                    app.queuePrompt(0, 1);
                }
            });
        }
        
        if (node.comfyClass === "FlowAnyChecker") {
            const passTriggerWidget = findWidgetByName(node, "pass_trigger");

            // Only hide the pass_trigger widget, keep mode visible
            if (passTriggerWidget) {
                passTriggerWidget.origType = passTriggerWidget.type;
                toggleWidget(node, passTriggerWidget, false);
            }
            
            node.addWidget("button", "✔️ Pass", "", () => {
                if (passTriggerWidget) {
                    passTriggerWidget.value = (passTriggerWidget.value + 1) % 1000;
                    app.queuePrompt(0, 1);
                }
            });
        }
    },
}); 