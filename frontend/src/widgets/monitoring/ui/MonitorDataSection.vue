<script setup lang="ts">
import ValueHistory from './ValueHistory.vue';
import type { MonitorData, MonitorDataTreeEntry } from '../../../entities/monitoring/model/monitoring.types.ts';
import { computed, ref } from 'vue';
import CodeBlock from './CodeBlock.vue';
import TextHistory from './TextHistory.vue';
import type { AttributeData } from '../model/attribute-data.types.ts';
import RawDataDialog from './RawDataDialog.vue';
import type { Aggregation } from '../model/aggregation.ts';
import AggregationUI from './AggregationUI.vue';

const props = defineProps({
    treeEntry: {
        type: Object as () => MonitorDataTreeEntry,
        required: true
    }
});

const monitorData = props.treeEntry.getParent();

defineEmits(["create-aggregation"]);

const openSubPanels = ref([]);

const valueTypeProcessing = {
    timestamp: (t:any) => new Date(t).toLocaleString()
}

const stringTypes = ["string", "timestamp", "static"];

const attributeHeaders = [
    {title: "Name", key: "name"},
    {title: "Value", key: "value"},
    {title: "Last Update", key: "lastUpdated"}
]

const valueHistoryHeaders = [
    {title: "Value", key: "value"},
    {title: "Timestamp", key: "timestamp"}
]

const chartAttributes = computed(() => {
    return getFilteredAttributes(chartFilter);
});

const tableAttributes = computed(() => {
    let attr = getFilteredAttributes((d:any, v:any) => !chartFilter(d, v));
    Object.entries(monitorData.comp_data).forEach(([key, value]) => {
        // Dont display duplicate "objectives" for instance
        if (attr.find(i => i.name == key)) {
            return;
        }

        attr.push({name: key, value: value, lastUpdated: "-", value_type: null, unit: null, history: [{value:value, timestamp: monitorData.created}]});
    });
    return attr;
});

function chartFilter(d:any, v:any) {
    return d.values.length >= 2 && !stringTypes.includes(d.value_type) && (v.value_type == "number" || v instanceof Number || typeof v === "number");
}

function getFilteredAttributes(filterFunc:Function) {
    const attrData = new Array<AttributeData>();

    Object.entries(monitorData.attributes).forEach(([n, data]) => {
        // Values that have an initial null/None value
        if (data.values.length == 0) {
            return;
        }

        const current = data.values[data.values.length - 1].value;
        //console.log(n, data.value_type, stringTypes.includes(data.value_type));
        
        if (!filterFunc(data, current)) {
            return;
        }

        const lastUpdated = new Date(data.values[data.values.length - 1].timestamp).toLocaleString();
        const currentValue = (data.value_type !== null && data.value_type in valueTypeProcessing) ? valueTypeProcessing[data.value_type](current) : String(current); 

        attrData.push({
            name: n,
            value: currentValue,
            lastUpdated: lastUpdated,
            value_type: data.value_type,
            unit: data.unit,
            history: data.values
        });
    });
    
    return attrData;
}

function getPanelTitle(d:MonitorData) {
    const n = d.key.split(".").pop();
    if (n === d.obj_class) {
        return n;
    }

    return n + " - " + d.obj_class;
}

</script>

<template>
    <div class="d-flex flex-row ga-2">
        <v-btn
            @click="$emit('create-aggregation', monitorData)"
            text="Create aggregation"
            variant="tonal"
            class="mb-2"
        ></v-btn>

        <RawDataDialog :data="monitorData" title="MonitorData"/>
    </div>

    <!--Display all aggregations attributes-->
    <div v-if="treeEntry.aggregations.length > 0">
        <h3 class="mb-2">Overviews</h3>
        <v-row class="mb-2">
            <template v-for="agg, i in treeEntry.aggregations" :key="'aggr-' + i">
                <v-col cols="3" class="col-wrap">
                    <AggregationUI
                        :aggregation="agg"
                    />
                </v-col>
                
            </template>
        </v-row>
    </div>

    <!--Display all table attributes-->
    <div v-if="tableAttributes.length > 0">
        <h3 class="mb-2">Attributes</h3>
        <v-data-table
            :headers="attributeHeaders"
            :items="tableAttributes"
            class="text-body-small rounded border text-start mb-2"
            density="compact"
            hide-default-footer
            show-expand
            expand-strategy="single"
        >
            <template v-slot:item.value="{ item }">
                <CodeBlock
                    v-if="item.value_type === 'code'"
                    class="my-2 w-100"
                    :code="item.value.toString()">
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

            <template v-slot:expanded-row="{ columns, item }">
                <tr>
                    <td
                        :colspan="columns.length"
                    >
                        <v-data-table
                            :headers="valueHistoryHeaders"
                            :items="item.history"
                            class="text-body-small text-start my-4 border"
                            density="compact"
                            hide-default-footer
                        >
                        <template v-slot:item.timestamp="{ item }">
                            {{ new Date(item.timestamp).toLocaleString() }}
                        </template>

                        </v-data-table>
                    </td>
                </tr>
            </template>
        </v-data-table>
    </div>
    
    <!--Display all chart attributes-->
    <v-row class="mt-2">
        <template v-for="attrData in chartAttributes" :key="'value-attr-' + attrData.name">
            <v-col cols="3" class="col-wrap">
                <ValueHistory
                    :name="attrData.name.toString()"
                    :value-history="attrData.history"
                    :id="'attributes-' + attrData.name + '-' + monitorData.obj_id"
                    :unit="attrData.unit !== null ? attrData.unit : ''"
                />
            </v-col>
        </template>
    </v-row>

    <!--Display all runtimes-->
    <div v-if="Object.keys(monitorData.runtimes).length > 0">
        <h3 class="my-2">Runtimes</h3>
        <v-row>
            <template v-for="[name, items] in Object.entries(monitorData.runtimes)" :key="'runtimes-' + name">
                <v-col cols="3" class="col-wrap">
                    <ValueHistory
                        :name="name"
                        :value-history="items"
                        :id="'runtimes-' + name + '-' + monitorData.obj_id"
                        unit="ms"
                    />
                </v-col>
            </template>
        </v-row>
    </div>

    <v-row v-if="treeEntry.children">
        <v-expansion-panels
            gap
            class="pa-3"
            multiple v-model="openSubPanels"
        >
            <template
                v-for="child in treeEntry.children"
                :key="child.getParent().obj_id"
            >
                <v-expansion-panel
                    class="border"
                    :value="child.getParent().obj_id"
                >
                    <v-expansion-panel-title color="grey-lighten-4">
                        <div class="d-flex flex-column ga-1">
                            <h3>{{ getPanelTitle(child.getParent()) }}</h3>
                            <p class="text-grey-darken-2" v-if="child.getParent().region !== null && child.getParent().region !== monitorData.region">{{ child.getParent().region }}</p>
                        </div>
                        
                    </v-expansion-panel-title>

                    <v-expansion-panel-text class="pb-2 pt-4">
                        <v-row class="justify-start flex-column">
                            <MonitorDataSection
                                :tree-entry="child"
                            />
                        </v-row>
                    </v-expansion-panel-text>
                </v-expansion-panel>
            </template>
        </v-expansion-panels>
    </v-row>
</template>

<style scoped>
    h3 {
        text-align: left;
    }

    .col-wrap {
        flex: 1 1 33%; 
        
        max-width: 100% !important;
    }
</style>