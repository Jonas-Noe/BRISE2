<script setup lang="ts">
import { computed } from 'vue';
import { useMainEventStore } from '../../../../entities/main/index.ts';
import { Aggregation } from '../../model/aggregation.ts';
import type { MonitorData } from '../../../../entities/monitoring/model/monitoring.types.ts';
import CodeBlock from '../CodeBlock.vue';
import TextHistory from '../TextHistory.vue';
import PlotlyRenderer from '../PlotlyRenderer.vue';

const props = defineProps({
    aggregation: {
        type: Object as () => Aggregation,
        required: true 
    }
});

const layout = {
    margin: { l: 0, r: 0, b: 0, t: 10},
    xaxis: {
        showgrid: false,
        automargin: true,
        type: 'date',
    },
    yaxis: {
        autorange: true,
        showgrid: false,
        automargin: true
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
    const agg = props.aggregation;

    for(const m of agg.monitors) {
        for(const attr of agg.attributes) {
            if (!(attr in m.attributes)) {
                continue;
            }

            data.push(_getAttributesDataEntries(m, attr));
        }

        for(const run of props.aggregation.runtimes) {
            if (!(run in m.runtimes)) {
                continue;
            }

            data.push(_getRuntimesDataEntries(m, run));
        }
    }
    
    return data;
});

/**
 * Handles the creation of attribute data entries based on the aggregation visual type
 * @param m Monitor
 * @param name Attribute name
 */
function _getAttributesDataEntries(m:MonitorData, name:string) {
    switch (props.aggregation.visualType) {
        case "list":
            return {
                name: name,
                monitor: m.full_key,
                type: "Attribute",
                value: m.attributes[name].values.slice().pop()?.value, // Current value
                value_type: m.attributes[name].value_type,
                unit: m.attributes[name].unit,
                history: m.attributes[name].values
            };
    
        default:
            return {
                x: m.attributes[name].values.slice().map(i => i.timestamp),
                y: m.attributes[name].values.slice().map(i => i.value),
                name: (props.aggregation.monitors.every(m => m.full_key === props.aggregation.monitors[0].full_key) ? "" : (m.full_key + ": ")) + name,
                type: props.aggregation.visualType.replace("plot_", ""),
            }
    }
}

/**
 * Handles the creation of runtime data entries based on the aggregation visual type
 * @param m Monitor
 * @param name Runtime name
 */
function _getRuntimesDataEntries(m:MonitorData, name:string) {
    switch (props.aggregation.visualType) {
        case "list":
            return {
                name: name,
                monitor: m.full_key,
                type: "Runtime",
                value: m.runtimes[name].slice().pop()?.value,
                value_type: null,
                unit: "ms",
                history: m.runtimes[name]
            };
    
        default:
            return {
                x: m.runtimes[name].slice().map(i => i.timestamp),
                y: m.runtimes[name].slice().map(i => i.value),
                name: (props.aggregation.monitors.every(m => m.full_key === props.aggregation.monitors[0].full_key) ? "" : (m.full_key + ": ")) + name,
                type: props.aggregation.visualType.replace("plot_", ""),
            }
    }
}

</script>

<template>
    <v-card
        v-if="aggregation.visualType.startsWith('plot_') && data.length > 0"
        border
        rounded
        class="text-start"
        :subtitle="aggregation.name ? aggregation.name : undefined">
        <v-card-text>
            <PlotlyRenderer
                :layout="aggregation.layout === null ? layout : aggregation.layout"
                :data="data"
                :height="aggregation.height"
            />            
        </v-card-text>
    </v-card>

    <!--Visual type: list-->
    <div
        v-if="aggregation.visualType === 'list' && data.length > 0"
        class="w-100 text-start">
        
        <h4 v-if="aggregation.name">{{ aggregation.name }}</h4>
        <v-data-table
            :items="data"
            class="text-body-small rounded border text-start"
            :group-by="[{key: 'type', order: 'asc'}]"
            :headers="[{ key: 'data-table-group', title: 'Type' },
                        { key: 'monitor', title: 'Monitor' },
                        { key: 'name', title: 'Name' },
                        { key: 'value', title: 'Value' }]"
            hide-no-data
            items-per-page="-1"
            hide-default-footer
            density="compact"
        >

            <template v-slot:item.value="{ item }">
                <CodeBlock
                    v-if="item.value_type === 'code'"
                    class="my-2 w-100"
                    :code="item.value">
                </CodeBlock>
                
                <TextHistory
                    v-else
                    :name="item.name.toString()"
                    :value-history="item.history"
                    :underline="false"
                    :unit="item.unit !== null ? item.unit : ''"
                />

                <!--<span v-else class="text-pre">{{ item.value }}</span>-->
            </template>

        </v-data-table>
    </div>
    
</template>