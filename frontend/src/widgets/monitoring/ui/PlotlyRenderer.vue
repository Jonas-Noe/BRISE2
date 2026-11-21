<script setup lang="ts">
import { onMounted, onUnmounted, watch } from 'vue';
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

// Ploty
const { plotlyInstance } = useMainEventStore();
const plotId = "plot-" + crypto.randomUUID();
let renderInterval: ReturnType<typeof setInterval> | null = null;

watch(props, () => {
    renderPlot();
});

function render() {
    const plotDiv = document.getElementById(plotId);

    if (!plotlyInstance || !plotDiv) {
        return false;
    }

    plotlyInstance.react(plotDiv, props.data, props.layout, {displaylogo: false, responsive: true});
    return true;
}

function renderPlot() {
    // Still trying
    if (renderInterval != null) {
        return;
    }

    // Try to render before starting the interval
    if(render() === true) {
        return;
    }

    renderInterval = setInterval(() => {
        if (!document.getElementById(plotId)) {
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

    const element = document.getElementById(plotId);
    if (element && plotlyInstance) {
        plotlyInstance.purge(element)
    }
});
</script>

<template>
    <div :id="plotId" :style="'width:100%; height:' + height + 'px;'"></div>
</template>