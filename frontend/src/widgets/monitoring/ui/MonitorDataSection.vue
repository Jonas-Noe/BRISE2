<script setup lang="ts">
import ValueHistory from './ValueHistory.vue';
import type { MonitorData, MonitorDataTreeEntry } from '../../../entities/monitoring/model/monitoring.types.ts';
import { computed, ref, shallowRef, watch } from 'vue';
import CodeBlock from './CodeBlock.vue';
import TextHistory from './TextHistory.vue';
import type { AttributeData } from '../model/attribute-data.types.ts';
import RawDataDialog from './RawDataDialog.vue';
import AggregationSection from './aggregation/AggregationSection.vue';
import { useMonitoringStore } from '../../../entities/monitoring/model/monitoring.store.ts';
import { NO_RECONF_KEYS } from '../model/reconfiguration.ts';

const props = defineProps({
    treeEntries: {
        type: Object as () => MonitorDataTreeEntry[],
        required: true
    }
});

const monitoringStore = useMonitoringStore();

const activeEntryKey = shallowRef(getActiveEntry().key);
const entrySelectionItems = props.treeEntries.map(e => {
    const m = e.getMonitor();
    const title = m.obj_class + " (" + new Date(m.created).toLocaleString() + ") " + (m.active ? " - [Active]" : "");
    return {title: title, value: e.key};
});

const activeEntry = computed(() => {
    return props.treeEntries.filter(e => e.key === activeEntryKey.value)[0];
});

const monitorData = computed(() => {
    return activeEntry.value.getMonitor();
});

defineEmits(["create-aggregation"]);

const openSubPanels = ref([]);

const valueTypeProcessing = {
    timestamp: (t:any) => new Date(t).toLocaleString(),
    code: (t:any) => t instanceof String ? t.toString() : t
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
    Object.entries(monitorData.value.comp_data).forEach(([key, value]) => {
        // Dont display duplicate "objectives" for instance
        if (attr.find(i => i.name == key)) {
            return;
        }

        attr.push({name: key, value: value, lastUpdated: "-", value_type: null, unit: null, history: [{value:value, timestamp: monitorData.value.created}]});
    });
    return attr;
});

function chartFilter(d:any, v:any) {
    return d.values.length >= 2 && !stringTypes.includes(d.value_type) && (v.value_type == "number" || v instanceof Number || typeof v === "number");
}

function getFilteredAttributes(filterFunc:Function) {
    const attrData = new Array<AttributeData>();

    Object.entries(monitorData.value.attributes).forEach(([n, data]) => {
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
        const processingFn = (data.value_type !== null && data.value_type in valueTypeProcessing) ? valueTypeProcessing[data.value_type] : (a:any) => String(a).toString();
        
        attrData.push({
            name: n,
            value: processingFn(current),
            lastUpdated: lastUpdated,
            value_type: data.value_type,
            unit: data.unit,
            history: data.values,
            processingFn: processingFn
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

function getActiveEntry() {
    const active = props.treeEntries.filter(m => m.getMonitor().active);
    if (active.length === 0) {
        return props.treeEntries.slice().sort((a, b) => b.getMonitor().created - a.getMonitor().created)[0]; // Return newest
    }

    if (active.length === 1) {
        return active[0];
    }

    return active.sort((a, b) => b.getMonitor().created - a.getMonitor().created)[0];
}

</script>

<template>
    <div class="d-flex flex-row ga-2">
        <v-btn
            @click="monitoringStore.openAggregationDialog(monitorData)"
            text="Create aggregation"
            variant="tonal"
            class="mb-2"
        ></v-btn>

        <v-btn
            @click="monitoringStore.openReconfigurationDialog(monitorData)"
            text="Reconfiguration"
            variant="tonal"
            class="mb-2"
            v-if="monitorData.active && !NO_RECONF_KEYS.includes(monitorData.key)"
        ></v-btn>

        <RawDataDialog :data="monitorData" title="MonitorData"/>

        <v-spacer/>

        <v-select
            v-model="activeEntryKey"
            label="Select Instance"
            :items="entrySelectionItems"
            variant="outlined"
            density="compact"
            v-if="treeEntries.length > 1"
        />
    </div>

    <!--Display all aggregations attributes-->
    <AggregationSection :aggregations="activeEntry.aggregations" />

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
                    :code="item.value">
                </CodeBlock>
                
                <TextHistory
                    v-else
                    :name="item.name.toString()"
                    :value-history="item.history"
                    :underline="false"
                    :unit="item.unit !== null ? item.unit : ''"
                    :value-processing="item.processingFn"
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

    <v-row v-if="activeEntry.children">
        <v-expansion-panels
            gap
            class="pa-3 mt-3"
            multiple v-model="openSubPanels"
        >

            <template
                v-for="[groupKey, children] in Object.entries(activeEntry.getGroupedChildren())"
                :key="activeEntry.key + groupKey"
            >
                <v-expansion-panel
                    class="border"
                    :value="activeEntry.key + groupKey"
                >
                    <v-expansion-panel-title color="grey-lighten-4">
                        <v-badge
                            location="right center"
                            color="primary"
                            offset-x="-20"
                            :content="children.length.toString()"
                        >
                            <div class="d-flex flex-column ga-1">
                                <h3>{{ getPanelTitle(children[0].getMonitor()) }}</h3>
                                <p class="text-grey-darken-2" v-if="children[0].getMonitor().region !== null && children[0].getMonitor().region !== monitorData.region">{{ children[0].getMonitor().region }}</p>
                            </div>
                        </v-badge>
                        
                    </v-expansion-panel-title>

                    <v-expansion-panel-text class="pb-2 pt-4">
                        <v-row class="justify-start flex-column">
                            <MonitorDataSection
                                :tree-entries="children"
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