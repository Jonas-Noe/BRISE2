<script setup lang="ts">
import { computed, nextTick, ref, shallowRef, useTemplateRef, watch } from 'vue';
import { MonitorDataTreeEntry, MonitoringDataTree, type MonitorData, type MonitoringData, type TreeViewItem } from '../../../../entities/monitoring/model/monitoring.types';
import { AGGREGATION_VISUAL_TYPES, AggregationBuilder } from '../../model/aggregation';
import { parseAttributeJson } from '../../../../shared/lib/parseJsonWithInfinity';
import JsonEditor from '../JsonEditor.vue';
import { NO_RECONF_KEYS } from '../../model/reconfiguration.ts';
import { requestReconfiguration } from '../../../../entities/reconfiguration/reconfiguration.api.ts';

const open = ref(false);

const form = useTemplateRef("form");

// Error messages/snackbar
const snackbar = ref(false);
const snackbarText = ref();
const snackbarColor = ref("error");

// Variation points
const variationPoints = shallowRef<Array<{title:string, value:string, desc:string}>>([]);
const selectedVariationPoint = shallowRef();

const sortedVariationPoints = computed(() => {
    return variationPoints.value.slice().sort((a, b) => a.title.localeCompare(b.title));
});

// Data
const data = ref<MonitoringData>();

// Config data
const configData = ref<Array<{vp:string, desc:string}>>([]);

// Add when VP was chosen
watch(selectedVariationPoint, (newSelection) => {
    if (!newSelection) {
        return;
    }

    addVP();
})

function show(comp:MonitorData|null, monitoringData:MonitoringData) {
    data.value = monitoringData;

    variationPoints.value = calcVPs();
    configData.value = [];

    // Add clicked monitor data variation point
    if (comp) {
        selectedVariationPoint.value = variationPoints.value.find(i => i.value === comp.key)?.value;
        addVP();
    }
    
    open.value = true;
}

function addVP() {
    if (!selectedVariationPoint.value) {
        return showError("Please select a variation point to reconfigure!");
    }
    
    const item = variationPoints.value.find(i => i.value === selectedVariationPoint.value);
    if (!item) {
        return showError("Code bug occured. Plese contact a developer");
    }

    if (configData.value.find(i => i.vp === item.value)) {
        return showError("This reconfiguration point was already added");
    }

    // Remove VP from selection options
    selectedVariationPoint.value = null;
    variationPoints.value = variationPoints.value.filter(i => i.value !== item.value);
    
    configData.value.push({vp: item.value, desc: item.desc});
}

function removeVP(item:{vp:string, desc:string}) {
    configData.value = configData.value.filter(i => i !== item);

    selectedVariationPoint.value = null;

    variationPoints.value.push({title: item.vp.replace("Predictor.", ""), value: item.vp, desc: item.desc});
    variationPoints.value = variationPoints.value.slice(); // Force an update of the select element
}

function showError(text:string) {
    snackbarColor.value = "error";
    snackbar.value = true;
    snackbarText.value = text;
    return null;
}

function showMessage(text:string) {
    snackbarColor.value = "success";
    snackbar.value = true;
    snackbarText.value = text;
    return null;
}

function calcVPs() {
    if (!data.value) {
        return [];
    }

    const vps = new Array<{title:string, value:string, desc:string}>();
    for(const m of Object.values(data.value)) {
        if (!m.active || vps.find(i => i.value === m.key) || NO_RECONF_KEYS.includes(m.key)) {
            continue;
        }

        const keys = Object.keys(m.attributes).filter(k => k.endsWith("description"));
        const values = keys.length === 0 ? [] : ("description" in keys ? m.attributes["description"].values : m.attributes[keys[0]].values);
        const desc = values.length === 0 ? "" : JSON.stringify(parseAttributeJson(values[values.length - 1].value), null, 4);

        vps.push({title: m.key.replace("Predictor.", ""), value: m.key, desc: desc});
    }

    return vps;
}

function copyToClipboard(text:string) {
    navigator.clipboard.writeText(text);
    showMessage("Copied to clipboard!");
}

async function done() {
    if (!form.value) {
        return;
    }

    // Just close
    if (configData.value.length === 0) {
        open.value = false;
        return;
    }

    // Validate JSON inputs
    const { valid } = await form.value.validate();
    if (!valid) {
        return;
    }

    // Send reconf request
    const reconf = [];
    for(const item of configData.value) {
        const vp = item.vp.split(".").pop();
        const parentNodes = item.vp.split(".").filter(i => i.includes("_") && i !== vp);
        reconf.push({
            "type": "variant",
            "data": {
                "vp": vp,
                "new_feature": JSON.parse(item.desc),
                "parent_nodes": parentNodes.length === 0 ? null : parentNodes
                }
            }
        );
    }

    // Signal that the reconfiguration is done
    reconf.push({"type": "done"});

    const response = await requestReconfiguration(reconf);
    if (response.status === "ok") {
        open.value = false;
        return;
    }

    if (response.status === "error") {
        showError(response.msg ? response.msg : "Unknown error occured!");
    }
}

defineExpose({show});
</script>

<template>
    <v-dialog
      v-model="open"
      max-width="90%"
    >
      <v-card
        title="Reconfigure Framework"
      >
        <v-card-text>
            <div class="d-flex flex-row ga-4">
                <v-select
                    v-model="selectedVariationPoint"
                    label="Variation Point"
                    :items=sortedVariationPoints
                    item-title="title"
                    item-value="value"
                    variant="outlined"
                    density="compact"
                />
                <!--<v-btn icon="mdi-plus" variant="tonal" density="comfortable" @click="addVP"></v-btn>-->
            </div>

            <v-divider class="mt-2 mb-4" />

            <v-form ref="form">
                <template
                    v-for="item in configData" :key=item.vp
                >
                    <v-sheet class="my-2 py-2" rounded>
                        <div class="d-flex flex-row align-center justify-space-between">
                            <h3 class="mb-2">{{ item.vp }}</h3>

                            <div class="d-flex ga-2">
                                <v-btn
                                    icon="mdi-clipboard-outline"
                                    variant="text"
                                    density="compact"
                                    @click="copyToClipboard(item.desc)"/>

                                <v-btn
                                    icon="mdi-delete-outline"
                                    variant="text"
                                    density="compact"
                                    @click="removeVP(item)"/>
                            </div>
                        </div>

                        <JsonEditor title="Description" v-model="item.desc"/>
                    </v-sheet>
                </template>
            </v-form>
            
        </v-card-text>

        <v-card-actions class="mx-2">
            <v-container fluid>
                <v-row class="ga-2">
                    <v-spacer></v-spacer>

                    <v-btn
                        class="ms-auto"
                        text="Cancel"
                        @click="open = false"
                    ></v-btn>

                    <v-btn
                        class="ms-auto"
                        text="Done"
                        variant="tonal"
                        @click="done"
                    ></v-btn>
                </v-row>
            </v-container>

            <v-snackbar
                :timeout="4000"
                :color="snackbarColor"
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