<script setup lang="ts">
import { onMounted, onUnmounted, useTemplateRef, watch } from 'vue';
import { useMainEventStore } from '../../../entities/main';

const props = defineProps({
    data: {
        type: Array,
        required: true
    },
    layout: {
        type: Object,
        required: false,
        default: {
            margin: { l: 0, r: 0, b: 0, t: 10 },
            xaxis: {
                autorange: true,
                automargin: true
            },
            yaxis: {
                autorange: true,
                automargin: true
            }
        }
    },
    height: {
        type: Number,
        required: false,
        default: 200
    }
})

// Plotly
const store = useMainEventStore();
const plotId = "plot-" + crypto.randomUUID();
const plotEl = useTemplateRef("plot-div");
let renderInterval: ReturnType<typeof setInterval> | null = null;
let resizeObserver: ResizeObserver|null = null;
let observing = false;

watch(props, () => {
    renderPlot();
});

function render() {
    if (!store.plotlyInstance || !plotEl.value) {
        return false;
    }

    store.plotlyInstance.react(plotEl.value, props.data, props.layout, {displaylogo: false, responsive: true});
    
    if (resizeObserver && !observing) {
        resizeObserver.observe(plotEl.value);
        observing = true;
    }

    return true;
}

function renderPlot() {
    // Still trying
    if (renderInterval !== null) {
        return;
    }

    // Try to render before starting the interval
    if(render() === true) {
        return;
    }

    renderInterval = setInterval(() => {
        if (!plotEl.value) {
            return;
        }

        if (renderInterval) {
            clearInterval(renderInterval);
        }
        
        render();
        renderInterval = null;
    }, 300);
}

onMounted(() => {
    renderPlot();

    resizeObserver = new ResizeObserver((entries) => {
        if (!store.plotlyInstance || !plotEl.value) {
            return;
        }

        if (entries[0].contentRect.height > 0) {
            store.plotlyInstance.Plots.resize(plotEl.value);
        }
    });
});

onUnmounted(() => {
    if (renderInterval) {
        clearInterval(renderInterval);
    }

    if (plotEl.value && store.plotlyInstance) {
        store.plotlyInstance.purge(plotEl.value)
    }

    if (resizeObserver) {
        resizeObserver.disconnect();
    }
});
</script>

<template>
    <div :id="plotId" ref="plot-div" :style="'width:100%; height:' + height + 'px;'"></div>
</template>