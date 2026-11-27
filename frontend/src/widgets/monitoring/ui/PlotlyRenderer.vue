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
            margin: { l: 30, r: 30, b: 30, t: 30 },
            xaxis: {
                autorange: true
            },
            yaxis: {
                autorange: true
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

watch(props, () => {
    renderPlot();
});

function render() {
    if (!store.plotlyInstance || !plotEl.value) {
        return false;
    }

    store.plotlyInstance.react(plotEl.value, props.data, props.layout, {displaylogo: false, responsive: true});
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
});

onUnmounted(() => {
    if (renderInterval) {
        clearInterval(renderInterval);
    }

    if (plotEl.value && store.plotlyInstance) {
        store.plotlyInstance.purge(plotEl.value)
    }
});
</script>

<template>
    <div :id="plotId" ref="plot-div" :style="'width:100%; height:' + height + 'px;'"></div>
</template>