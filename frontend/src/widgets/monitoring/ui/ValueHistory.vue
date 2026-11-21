<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted, watch, watchEffect, nextTick } from 'vue'
import { MainEvent, useMainEventStore } from '../../../entities/main';

const props = defineProps({
    name: {
        type: String,
        required: true
    },
    valueHistory: {
        type: Array<{value: number, timestamp: number}>,
        required: true
    },
    id: {
        type: String,
        required: true
    },
    unit: {
        type: String,
        required: false,
        default: ""
    }
});

// Current value
const currentValue = computed(() => {
    return props.valueHistory[props.valueHistory.length - 1];
});

// Ploty
const store = useMainEventStore();
const plotId = "plot-" + props.id;
let renderInterval: ReturnType<typeof setInterval> | null = null;

// Render updates
watch(props.valueHistory, () => {
    renderPlot();
});

function formatTimestamp(t:number) {
    const d = new Date(t);
    return d.toTimeString().split(" ")[0] + "." + d.getMilliseconds();
}

function avg() {
    let sum = 0;
    let processed = 0;

    props.valueHistory.forEach(i => {
        if (i.value === null) {
            return;
        }

        sum += i.value;
        processed ++;
    });

    return sum / (processed === 0 ? 1 : processed);
}

function min() {
    return Math.min(...props.valueHistory.filter(i => i.value !== null).map(i => i.value));
}

function max() {
    return Math.max(...props.valueHistory.filter(i => i.value !== null).map(i => i.value));
}

function render() {
    const Plotly = store.plotlyInstance;
    const plotDiv = document.getElementById(plotId);

    if (!Plotly || !plotDiv) {
        return false;
    }
    
    var data = [
        {
            x: props.valueHistory.slice().map(i => i.timestamp),
            y: props.valueHistory.slice().map(i => i.value),
            type: 'scatter',
            fill: 'tonexty'
        }
    ];

    var layout = {
        margin: { l: 35, r: 0, b: 30, t: 30 },
        xaxis: {
            showgrid: false,
            type: 'date',
        },
        yaxis: {
            autorange: true,
            showgrid: false,
        }
    }

    Plotly.react(plotDiv, data, layout, {displaylogo: false, responsive: true});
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
    const Plotly = store.plotlyInstance;

    if (element && Plotly) {
        Plotly.purge(element)
    }
});

</script>

<template>
    <v-card
        :title="name"
        class="text-left"
    >
        <template v-slot:subtitle>
            <div class="d-flex flex-row justify-space-between flex-wrap">
                <span>Current: {{ currentValue.value?.toFixed(5) }} {{ unit }}</span>
                <span v-if="valueHistory.length > 1">Avg: {{ avg().toFixed(3) }} {{ unit }}</span>
                <span v-if="valueHistory.length > 1">Min: {{ min().toFixed(3) }} {{ unit }}</span>
                <span v-if="valueHistory.length > 1">Max: {{ max().toFixed(3) }} {{ unit }}</span>
                <span>Measurements: {{ valueHistory.length }}</span>
            </div>
        </template>

        <template v-slot:text v-if="valueHistory.length >= 2">
            <div :id="plotId" style="width:100%; height:200px;"></div>
        </template>
    </v-card>
    <!--<div class="header mb-2">
        <h4>{{ name }}</h4>
        <p>Current: <span>{{ currentValue.value }}</span></p>
    </div>


    <div :id="'plot-' + name" style="width:100%; height:300px;"></div>-->

</template>

<style lang="css" scoped>
    .header {
        text-align: left;
    }
</style>