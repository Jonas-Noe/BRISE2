<script setup lang="ts">
import { computed, nextTick, ref, shallowRef } from 'vue';
import { MonitorDataTreeEntry, MonitoringDataTree, type MonitorData, type MonitoringData, type TreeViewItem } from '../../../../entities/monitoring/model/monitoring.types';
import { keyWithoutEnumeration } from '../../../../entities/monitoring/monitoring.utils';
import { AGGREGATION_VISUAL_TYPES, AggregationBuilder } from '../../model/aggregation';
import { useMonitoringStore } from '../../../../entities/monitoring/model/monitoring.store';


const open = ref(false);

// TreeView
const selected = shallowRef<Array<TreeViewItem>>([]);

// Error messages/snackbar
const snackbar = ref(false);
const snackbarText = ref();

// Groupings
const groupings = shallowRef([0]);// 0 -> component type, 1 -> region

// Visual type
const visualTypeSelected = shallowRef(AGGREGATION_VISUAL_TYPES[0].value);

// Data
const monitor = ref<MonitorData|null>();
const data = ref<MonitoringData>();
const resultCallback = ref();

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

function show(comp:MonitorData|null, monitoringData:MonitoringData, callback:(aggregationBuilder:AggregationBuilder) => any) {
    resultCallback.value = callback;

    // Reset dialog
    groupings.value = [0];
    visualTypeSelected.value = AGGREGATION_VISUAL_TYPES[0].value;

    monitor.value = comp;
    data.value = monitoringData;

    open.value = true;
}

function _addNodeToItems(node:MonitorDataTreeEntry, itemsParent:Object[]) {
    const item = {
        id: node.key,
        title: _getNodeTitle(node),
        children: [],
    } as TreeViewItem;

    itemsParent.push(item);

    if (!item.children) {
        console.error("No children array available. Code bug!");
        return;
    }

    // Add attributes, runtimes, etc.
    for (const m of node.monitors) {
        for(const attr of Object.keys(m.attributes)) {
            const id = node.key + ":ATTR:" + attr;
            if (item.children.find(i => i.id === id)) {
                continue;
            }

            item.children.push({
                id: node.key + ":ATTR:" + attr,
                title: attr,
                prependIcon: "mdi-variable", 
                treeEntry: node,
                targetType: "attribute",
                targetName: attr
            });
        }

        for(const run of Object.keys(m.runtimes)) {
            const id = node.key + ":RUN:" + run;
            if (item.children.find(i => i.id === id)) {
                continue;
            }

            item.children.push({
                id: node.key + ":RUN:" + run,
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

function _getNodeTitle(node:MonitorDataTreeEntry) {
    if (getGroupingFunction() === null) {
        return node.monitors[0].key.split(".").pop()?.replaceAll("*", "");
    }
    
    const groupName = getGroupingFunction()(node.monitors[0]);
    return groupName.split(".").pop()?.replaceAll("*", ""); 
}

function getGroupingFunction() {
    const type = groupings.value.includes(0);
    const region = groupings.value.includes(0);

    if (type) {
        const parentKey = !monitor.value ? "" : monitor.value.full_key;

        return (m:MonitorData) => {
            if (m.full_key === parentKey) {
                return m.full_key;
            }

            // Removes all other identifiers from the full key and replaces them
            // with a * for old child features
            const childParts = m.full_key.replace(parentKey + ".", "")
                .split(".")
                .map(i => i.split("_").shift());
            return parentKey + (parentKey !== "" ? "." : "") + childParts.join("*.") + "*";
        }
    }

    return null;
}

/**
 * Build aggregation or show an error
 */
function buildAggregation() {
    if (selected.value.length === 0) {
        return showError("Please select at least 1 value!");
    }

    const parent = monitor.value;
    if (parent === undefined) {
        console.error("No monitor set as parent", parent);
        return;
    }

    return new AggregationBuilder(
        parent === null ? "" : parent.full_key,
        selected.value.map(i => i.id),
        null,
        visualTypeSelected.value
    );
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
            <v-row class="align-end">
                <v-col>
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
                </v-col>

                <v-col>
                    <v-select
                        v-model="visualTypeSelected"
                        label="Visual Type"
                        :items=AGGREGATION_VISUAL_TYPES
                        item-title="title"
                        item-value="value"
                        variant="outlined"
                        density="compact"
                    />
                </v-col>
            </v-row>
            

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