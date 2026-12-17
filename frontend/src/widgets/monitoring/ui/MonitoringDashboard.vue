<script setup lang="ts">
import { storeToRefs } from 'pinia';
import { useMonitoringStore } from '../../../entities/monitoring/model/monitoring.store.ts';
import { MonitorDataTreeEntry, type MonitorData } from '../../../entities/monitoring/model/monitoring.types.ts';
import MonitorDataSection from './MonitorDataSection.vue';
import { onMounted, ref, computed, useTemplateRef } from 'vue';
import RawDataDialog from './RawDataDialog.vue';
import type { ComponentExposed } from 'vue-component-type-helpers'
import { Aggregation, AggregationBuilder } from '../model/aggregation.ts';
import AggregationSection from './aggregation/AggregationSection.vue';
import AggregationDialog from './aggregation/AggregationDialog.vue';
import { AGGREGATION_PRESETS } from '../model/aggregation-presets.ts';
import ReconfigurationDialog from './reconfiguration/ReconfigurationDialog.vue';
import DumpDialog from './DumpDialog.vue';

const topLevelOrder = [
    "General",
    "Experiment",
    "Predictor",
    "Predictor.Model*",
    "*",
    ""
]

const openPanels = ref(['General', 'Predictor', 'Experiment']);
const aggregationDialog = useTemplateRef<ComponentExposed<typeof AggregationDialog>>("aggregationDialog");
const reconfigurationDialog = useTemplateRef<ComponentExposed<typeof ReconfigurationDialog>>("reconfigurationDialog");
const dumpDialog = useTemplateRef<ComponentExposed<typeof DumpDialog>>("dumpDialog");

// Templates are used to create aggreations for certain/multiple monitor components
const aggregationBuilders = ref<AggregationBuilder[]>(AGGREGATION_PRESETS);
const noParentAggregations = ref<Aggregation[]>([]);

onMounted(() => {
    
});

const monitoringStore = useMonitoringStore();
const { monitoringData, monitoringDataTree } = storeToRefs(monitoringStore);
monitoringStore.initMonitoring();

const topLevelComponents = computed(() => {
    const comps = Object.values(monitoringData.value).filter(item => !item.key.includes(".") || (item.key.startsWith("Predictor.Model") && item.key.split(".").length == 2));
    
    comps.sort((a, b) => {
        let indexA = getKeySortIndex(a.key);
        let indexB = getKeySortIndex(b.key);

        const s = indexA - indexB;
        return s == 0 ? a.key.localeCompare(b.key) : s;
    });

    return comps;
});

function getKeySortIndex(key:string) {
    if (key.startsWith("Predictor.Model")) {
        return topLevelOrder.indexOf("Predictor.Model*");
    }

    return topLevelOrder.includes(key) ? topLevelOrder.indexOf(key) : topLevelOrder.indexOf("*");
}

const componentGroups = computed(() => {
    let subtrees = {} as {
        [key:string]: MonitorDataTreeEntry[]
    };

    const monitorValues = Object.values(monitoringData.value);

    // Re calc "root"/no parent aggregations
    noParentAggregations.value = aggregationBuilders.value
        .filter(b => b.parentPattern === "")
        .filter(b => b.createConditionsMatch(monitoringData.value, null))
        .map(b => b.createAggregation(null, monitorValues));

    // Custom tree, that handles models as root level elements
    topLevelComponents.value.forEach(parentComp => {
        if (monitoringDataTree.value === null) {
            return;
        }

        const pFullKey = parentComp.full_key;
        const entry = monitoringDataTree.value.getEntry(parentComp).copy();

        // To handle Models as top level components as well
        if (parentComp.key === "Predictor") {
            entry.children = {};
        }

        if (pFullKey in subtrees) {
            subtrees[pFullKey].push(entry);
        } else {
            subtrees[pFullKey] = [entry];
        }

        // Add aggregations
        for (const template of aggregationBuilders.value) {
            for (const node of entry.nodeIterator()) {
                node.aggregations = node.aggregations ? node.aggregations : [];
                
                if (!template.createConditionsMatch(monitoringData.value, node.getMonitor())) {
                    continue;
                }

                if (template.isHolder(node.getMonitor())) {
                    const agg = template.createAggregation(node.getMonitor(), monitorValues);
                    node.aggregations.push(agg);
                }
            }
        }
    });

    //console.log(monitoringDataTree.value?.tree);
    
    return subtrees;
});

function showAll() {
    openPanels.value = topLevelComponents.value.map(i => i.full_key);
}

function hideAll() {
    openPanels.value = [];
}

function getPanelTitle(d:MonitorData) {
    if(d.key === "") {
        return "Other";
    }

    const n = d.key.split(".").pop();
    if (n === d.obj_class || d.obj_class === "" || n === undefined) {
        return n;
    }

    return n + (d.obj_class === "Model" ? "" : " - " + d.obj_class);
}

function openAggregationDialog(comp: MonitorData|null) {
    aggregationDialog.value?.show(comp, monitoringData.value, (builder) => {
        aggregationBuilders.value.push(builder);
        //console.log("Build:", builder);
    });
}

function openReconfigurationDialog(comp:MonitorData|null) {
    reconfigurationDialog.value?.show(comp, monitoringData.value);
}

function openDumpDialog() {
    dumpDialog.value?.show();
}

// Set dialog callback
monitoringStore.openAggregationDialog = openAggregationDialog
monitoringStore.openReconfigurationDialog = openReconfigurationDialog

</script>

<template>
    <DumpDialog ref="dumpDialog"/>

    <div v-if="Object.keys(monitoringData).length == 0" class="d-flex flex-column align-start">
        <div class="mb-2">
            <v-btn
                @click="openDumpDialog"
                text="Upload dump"
                variant="tonal"
            ></v-btn>
        </div>
        

        <div class="d-flex justify-center w-100 mt-6 position-relative">
            <v-progress-circular indeterminate :size="70" :width="6" />
        </div>
        
    </div>

    <div v-else>
        <AggregationDialog
            ref="aggregationDialog"
        />

        <ReconfigurationDialog
            ref="reconfigurationDialog"
        />

        <div class="d-flex mb-4 ga-2">
            <v-btn
                @click="openAggregationDialog(null)"
                text="Create aggregation"
                variant="tonal"
                class="mb-2"
            ></v-btn>

            <v-btn
                @click="openReconfigurationDialog(null)"
                text="Reconfiguration"
                variant="tonal"
                class="mb-2"
            ></v-btn>

            <RawDataDialog :data="monitoringData"/>

            <v-btn
                @click="openDumpDialog"
                text="Upload dump"
                variant="tonal"
                class="mb-2"
            ></v-btn>
        </div>

        <v-card
            title="Filter"
            border
            class="mb-4 text-left"
        >
            <v-card-text>
                <div class="text-center d-flex ga-4">
                    <v-btn @click="showAll" border elevation="1" density="comfortable">
                        Show all
                    </v-btn>

                    <v-btn @click="hideAll" border elevation="1" density="comfortable">
                        Close all
                    </v-btn>
                </div>
            </v-card-text>
        </v-card>

        <AggregationSection :aggregations="noParentAggregations" />
        
        <v-expansion-panels
            gap
            eager
            multiple v-model="openPanels"
        >
            <template
                v-for="[groupKey, member] in Object.entries(componentGroups)"
                :key="groupKey"
            >
                <v-expansion-panel
                    class="border"
                    :value="groupKey"
                >
                    <v-expansion-panel-title color="grey-lighten-4">
                        <v-badge
                            location="right center"
                            color="primary"
                            offset-x="-20"
                            :content="member.length.toString()">

                            <div class="d-flex flex-column ga-1">
                                <h3>{{ getPanelTitle(member[0].getMonitor()) }}</h3>
                                <p class="text-grey-darken-2" v-if="member[0].getMonitor().region !== null">{{ member[0].getMonitor().region }}</p>
                            </div>
                        </v-badge>
                        
                    </v-expansion-panel-title>

                    <v-expansion-panel-text class="pb-2 pt-4">
                        <v-row class="justify-start flex-column">
                            <MonitorDataSection
                                :tree-entries="member"
                                @create-aggregation="openAggregationDialog"
                            />
                        </v-row>
                    </v-expansion-panel-text>
                </v-expansion-panel>
            </template>
        </v-expansion-panels>

    </div>
    
</template>

<style lang="css" scoped>
    h1, h2, p {
        text-align: left;
    }
</style>