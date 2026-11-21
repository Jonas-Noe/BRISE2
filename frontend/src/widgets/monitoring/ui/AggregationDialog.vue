<script setup lang="ts">
import { computed, nextTick, ref, shallowRef } from 'vue';
import { MonitorDataTreeEntry, MonitoringDataTree, type MonitorData, type MonitoringData, type TreeViewItem } from '../../../entities/monitoring/model/monitoring.types';
import { keyWithoutEnumeration } from '../../../entities/monitoring/monitoring.utils';
import { AggregationBuilder } from '../model/aggregation';

const resultCallback = ref();

const open = ref(false);
const selected = shallowRef<Array<TreeViewItem>>([]);

const snackbar = ref(false);
const snackbarText = ref();

const groupings = shallowRef([0]);// 0 -> component type, 1 -> region
const monitor = ref<MonitorData|null>();
const data = ref<MonitoringData>();

const items = computed(() => {
    if (data.value === undefined || monitor.value === undefined) {
        return [];
    }

    const dataTree = new MonitoringDataTree(data.value, monitor.value, getGroupingFunction());
    
    const viewItems = new Array<TreeViewItem>();
    for(const node of Object.values(dataTree.tree)) {
        _addNodeToItems(node, viewItems);
    }

    selected.value = [];

    //console.log(viewItems);
    return viewItems;
});

function show(comp:MonitorData|null, monitoringData:MonitoringData, callback:(aggregation:Aggregation) => any) {
    resultCallback.value = callback;
    groupings.value = [0];
    groupings.value = [];

    data.value = undefined; // Display loading
    open.value = true;

    monitor.value = comp;
    data.value = monitoringData;
    
    // Not working
    /*nextTick(() => {
        
    });*/
}

function _addNodeToItems(node:MonitorDataTreeEntry, itemsParent:Object[]) {
    const title = getGroupingFunction() !== null ? getGroupingFunction()(node.monitors[0]).split(".").pop() : node.monitors[0].key.split(".").pop()

    const item = {
        id: node.key,
        title: title,
        children: [],
    } as TreeViewItem;

    itemsParent.push(item);

    if (!item.children) {
        console.error("No children array available. Code bug!");
        return;
    }

    // Add attributes, runtimes, etc.
    for (const monitor of node.monitors) {
        for(const attr of Object.keys(monitor.attributes)) {
            const id = node.key + "_attr_" + attr;
            if (item.children.find(i => i.id === id)) {
                continue;
            }

            item.children.push({
                id: node.key + "_attr_" + attr,
                title: attr,
                prependIcon: "mdi-variable", 
                treeEntry: node,
                targetType: "attribute",
                targetName: attr
            });
        }

        for(const run of Object.keys(monitor.runtimes)) {
            const id = node.key + "_run_" + run;
            if (item.children.find(i => i.id === id)) {
                continue;
            }

            item.children.push({
                id: node.key + "_run_" + run,
                title: run,
                prependIcon: "mdi-timer",
                treeEntry: node,
                targetType: "runtime",
                targetName: run
            });
        }
    }
    
    
    if (Object.keys(node.children).length === 0) {
        return;
    }

    // Add children
    for(const child of Object.values(node.children)) {
        _addNodeToItems(child, item.children);
    }
}

function getGroupingFunction() {
    const type = groupings.value.includes(0);
    const region = groupings.value.includes(0);

    if (type) {
        return (m:MonitorData) => {
            return keyWithoutEnumeration(m.key);
        }
    }

    return null;
}

/**
 * Build aggregation or show an error
 */
function buildAggregation() {
    console.log(selected.value);
    
    if (selected.value.length === 0) {
        return showError("Please select at least 1 value!");
    }

    const parent = monitor.value;

    // Build include function
    const includeDataFn = (m:MonitorData) => {

    }

    const attributes = selected.value.filter(i => i.targetType === "attribute").map(i => i.targetName);
    const runtimes = selected.value.filter(i => i.targetType === "runtime").map(i => i.targetName);

    const includeFn = getIncludeFunction();

    if (!includeFn) {
        return showError("Grouping currently not supported!");
    }

    return new AggregationBuilder(parent, attributes, runtimes);
}

function getIncludeFunction() {
    const type = groupings.value.includes(0);
    const region = groupings.value.includes(0);

    if (type && !region) {
        return (m:MonitorData) => keyWithoutEnumeration(m.key).split(".").pop() 
    }

    return null;
}

function showError(text:string) {
    snackbar.value = true;
    snackbarText.value = text;
    return null;
}

function done() {
    const aggregation = buildAggregation();
    if (aggregation === null) {
        return;
    }

    open.value = false;
    resultCallback.value(aggregation);
}

defineExpose({show});
</script>

<template>
    <v-dialog
      v-model="open"
      max-width="100%"
    >
      <v-card
        title="Create Aggregation"
      >
        <v-card-text>
            <h4>Grouping</h4>
            <v-chip-group
                v-model="groupings"
                column
                multiple
            >
                <v-chip
                    text="Component Type"
                    variant="outlined"
                    filter
                />

                <v-chip
                    text="Region"
                    variant="outlined"
                    filter
                />
            </v-chip-group>

            <p v-for="s in selected" :key="s.id">{{ s.id }}</p>

            <v-divider></v-divider>

            <v-progress-circular indeterminate :size="70" :width="6" class="mt-6" v-if="items.length == 0"></v-progress-circular>

            <v-treeview
                :items="items"
                v-model:selected="selected"
                item-value="id"
                density="comfortable"
                indent-lines
                selectable
                select-strategy="leaf"
                return-object
                v-else
                >
                
                <template v-slot:prepend="{ item, isOpen }">
                    <v-icon :icon="item.children ? (isOpen ? 'mdi-folder-open' : 'mdi-folder') : item.prependIcon"></v-icon>
                </template>
            </v-treeview>

            
        </v-card-text>

        <v-card-actions class="mx-2">
            <v-container fluid>
                <v-row class="ga-2">
                    <p>Selected: {{ selected.length }}</p>

                    <v-spacer></v-spacer>

                    <v-btn
                        class="ms-auto"
                        text="Close"
                        @click="open = false"
                    ></v-btn>

                    <v-btn
                        class="ms-auto"
                        text="Create"
                        variant="tonal"
                        @click="done"
                    ></v-btn>
                </v-row>
            </v-container>

            <v-snackbar
                :timeout="4000"
                color="error"
                v-model="snackbar"
            >
            
                {{ snackbarText }}

                <template v-slot:actions>
                    <v-btn variant="text" @click="snackbar = false">
                        X
                    </v-btn>
                </template>
            </v-snackbar>
        </v-card-actions>
      </v-card>
    </v-dialog>
</template>

<style lang="css" scoped>

</style>