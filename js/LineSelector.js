import { app } from "../../scripts/app.js";

function createGutter(textarea) {
    const wrapper = document.createElement("div");
    wrapper.style.position = "relative";

    const parent = textarea.parentElement || document.body;
    parent.insertBefore(wrapper, textarea);
    wrapper.appendChild(textarea);

    const gutter = document.createElement("div");
    gutter.className = "nba-line-gutter";
    Object.assign(gutter.style, {
        position: "absolute",
        left: "0",
        top: "0",
        bottom: "0",
        width: "36px",
        background: "var(--comfy-input-bg)",
        borderRight: "1px solid var(--border-color)",
        color: "var(--descrip-text)",
        font: "11px/16px ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, 'Liberation Mono', 'Courier New', monospace",
        textAlign: "right",
        padding: "6px 6px 6px 0",
        pointerEvents: "none",
        overflow: "hidden",
        borderTopLeftRadius: "6px",
        borderBottomLeftRadius: "6px",
    });
    wrapper.appendChild(gutter);

    textarea.style.paddingLeft = "44px";
    textarea.addEventListener("input", () => updateGutter(textarea, gutter));
    textarea.addEventListener("scroll", () => syncScroll(textarea, gutter));
    updateGutter(textarea, gutter);
}

function updateGutter(textarea, gutter) {
    const lines = textarea.value.split(/\n/).length || 1;
    const scrollTop = textarea.scrollTop;
    const lineHeight = parseFloat(getComputedStyle(textarea).lineHeight || "16");
    const visible = Math.ceil(textarea.clientHeight / lineHeight) + 5;
    const start = Math.floor(scrollTop / lineHeight) + 1;
    const end = Math.min(lines, start + visible);
    let html = "";
    for (let i = start; i <= end; i++) {
        html += `<div style="height:${lineHeight}px">${i}</div>`;
    }
    gutter.style.transform = `translateY(${-(scrollTop % lineHeight)}px)`;
    gutter.innerHTML = html;
}

function syncScroll(textarea, gutter) {
    updateGutter(textarea, gutter);
}

app.registerExtension({
    name: "NBA.LineSelectorUI",
    async beforeRegisterNodeDef(nodeType, nodeData) {
        if (nodeData?.name !== "LineSelector") return;

        const onNodeCreated = nodeType.prototype.onNodeCreated;
        nodeType.prototype.onNodeCreated = function () {
            const r = onNodeCreated ? onNodeCreated.apply(this, arguments) : undefined;
            const node = this;
            if (!node.widgets) return r;

            const textWidget = node.widgets.find((w) => w.name === "text" && w.type === "string");
            if (!textWidget) return r;

            // Build overlay textarea + gutter
            const textarea = document.createElement("textarea");
            Object.assign(textarea.style, {
                position: "absolute",
                resize: "none",
                border: "none",
                outline: "none",
                background: "var(--comfy-input-bg)",
                color: "var(--input-text)",
                borderRadius: "6px",
                font: "12px/16px ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, 'Liberation Mono', 'Courier New', monospace",
                boxSizing: "border-box",
                padding: "6px 8px 6px 44px",
                zIndex: 1,
            });
            textarea.className = "nba-lineselector-textarea";
            textarea.value = String(textWidget.value ?? "");

            textarea.addEventListener("input", () => {
                textWidget.value = textarea.value;
                if (textWidget.callback) textWidget.callback(textWidget.value);
            });

            document.body.appendChild(textarea);
            createGutter(textarea);

            const overlay = {
                type: "nbaLineOverlay",
                name: "nbaLineOverlay",
                parent: node,
                draw: function (ctx) {
                    const margin = 10;
                    const elRect = ctx.canvas.getBoundingClientRect();
                    const transform = new DOMMatrix()
                        .scaleSelf(elRect.width / ctx.canvas.width, elRect.height / ctx.canvas.height)
                        .multiplySelf(ctx.getTransform())
                        .translateSelf(margin, margin + (textWidget.y ?? 0));

                    const h = (textWidget.computedHeight || (textWidget.computeSize ? textWidget.computeSize()[1] : 120)) - margin * 2;
                    const w = (node.size?.[0] || 350) - margin * 2;

                    Object.assign(textarea.style, {
                        transformOrigin: "0 0",
                        transform: transform,
                        width: `${w}px`,
                        height: `${h}px`,
                        left: "0px",
                        top: "0px",
                    });
                },
                onRemove: () => {
                    textarea.remove();
                },
            };

            node.addCustomWidget(overlay);

            // Ensure offscreen clean-up behaviour
            app.canvas.onDrawBackground = function () {
                for (let n of app.graph._nodes) {
                    for (let w of n.widgets || []) {
                        if (w && w.type === "nbaLineOverlay") {
                            textarea.style.left = "-8000px";
                            textarea.style.position = "absolute";
                        }
                    }
                }
            };

            const oldOnRemoved = node.onRemoved;
            node.onRemoved = function () {
                textarea.remove();
                if (oldOnRemoved) oldOnRemoved.apply(this, arguments);
            };

            return r;
        };
    },
});


