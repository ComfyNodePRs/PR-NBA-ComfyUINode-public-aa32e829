import { app } from "../../scripts/app.js";
import { api } from "../../scripts/api.js";

// Listen for bypass state events from the FlowSetState node
api.addEventListener("impact-node-bypass-state", ({ detail }) => {
    const { node_id, is_bypassed } = detail;
    
    // Get the node by ID
    const node = app.graph.getNodeById(node_id);
    if (!node) {
        console.warn(`FlowSetState: Node ${node_id} not found`);
        return;
    }
    
    // Set the bypass state
    // Node mode: 0 = active, 2 = muted, 4 = bypassed
    if (is_bypassed) {
        node.mode = 4; // Bypass mode
    } else {
        node.mode = 0; // Active mode
    }
    
    // Update the node display
    app.canvas.setDirty(true);
    
    console.log(`FlowSetState: Set node ${node_id} to bypassed`);
});

// Listen for mute state events from the FlowSetState node
api.addEventListener("impact-node-mute-state", ({ detail }) => {
    const { node_id, is_active } = detail;
    
    // Get the node by ID
    const node = app.graph.getNodeById(node_id);
    if (!node) {
        console.warn(`FlowSetState: Node ${node_id} not found`);
        return;
    }
    
    // Set the state based on is_active
    // Node mode: 0 = active, 2 = muted, 4 = bypassed
    if (is_active) {
        node.mode = 0; // Active mode
    } else {
        node.mode = 2; // Mute mode
    }
    
    // Update the node display
    app.canvas.setDirty(true);
    
    console.log(`FlowSetState: Set node ${node_id} to ${is_active ? 'active' : 'muted'}`);
});
