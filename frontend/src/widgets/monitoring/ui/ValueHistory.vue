<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted, watch, watchEffect, nextTick } from 'vue'
import { MainEvent, useMainEventStore } from '../../../entities/main';
import PlotlyRenderer from './PlotlyRenderer.vue';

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

const layout = {
    margin: { l: 0, r: 0, b: 0, t: 10 },
    xaxis: {
        showgrid: false,
        automargin: true,
        type: 'date',
    },
    yaxis: {
        autorange: true,
        showgrid: false,
        automargin: true,
    }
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

const data = computed(() => {
    return [
        {
            x: props.valueHistory.slice().map(i => i.timestamp),
            y: props.valueHistory.slice().map(i => i.value),
            type: 'scatter',
            fill: 'tonexty'
        }
    ];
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
            <PlotlyRenderer
                :data="data"
                :layout="layout"
            />
        </template>
    </v-card>

</template>

<style lang="css" scoped>
    .header {
        text-align: left;
    }
</style>