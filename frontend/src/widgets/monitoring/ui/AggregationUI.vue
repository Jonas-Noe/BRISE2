<script setup lang="ts">
import { computed } from 'vue';
import { useMainEventStore } from '../../../entities/main';
import { Aggregation } from '../model/aggregation';
import PlotlyRenderer from './PlotlyRenderer.vue';

const props = defineProps({
    aggregation: {
        type: Object as () => Aggregation,
        required: true 
    }
});

const layout = {
    margin: { l: 35, r: 0, b: 30, t: 30 },
    xaxis: {
        showgrid: false,
        type: 'date',
    },
    yaxis: {
        autorange: true,
        showgrid: false,
    },
    showlegend: true,
	legend: {
        orientation: "h",
        y: -0.35,
        x: 0
    }
}

const data = computed(() => {
    // Custom data function
    if (props.aggregation.dataFn !== null) {
        return props.aggregation.dataFn(props.aggregation);
    }

    const data = [];

    for(const m of props.aggregation.monitors) {
        for(const attr of props.aggregation.attributes) {
            if (!(attr in m.attributes)) {
                continue;
            }

            data.push({
                x: m.attributes[attr].values.slice().map(i => i.timestamp),
                y: m.attributes[attr].values.slice().map(i => i.value),
                name: "Attribute: " + attr,
                type: 'scatter',
            });
        }

        for(const run of props.aggregation.runtimes) {
            if (!(run in m.runtimes)) {
                continue;
            }

            data.push({
                x: m.runtimes[run].slice().map(i => i.timestamp),
                y: m.runtimes[run].slice().map(i => i.value),
                name: "Runtime: " + run,
                type: 'scatter',
            });
        }
    }

    return data;
});

</script>

<template>
    <v-card border rounded>
        <v-card-text>
            <PlotlyRenderer
                :layout="aggregation.layout === null ? layout : aggregation.layout"
                :data="data"
                v-if="data.length > 0"
            />
        </v-card-text>
    </v-card>
</template>