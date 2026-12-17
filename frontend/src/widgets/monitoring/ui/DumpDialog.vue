<script setup lang="ts">
import { ref } from 'vue';
import { parseJsonWithInfinity } from '../../../shared/lib';
import { useMonitoringStore } from '../../../entities/monitoring/model/monitoring.store';

const open = ref(false);
const file = ref();

const store = useMonitoringStore();

function show() {
    file.value = undefined;
    open.value = true;
}

function uploadFile() {
    if (!file.value) {
        return;
    }

    const reader = new FileReader();

    reader.onload = () => {
      try {
        const parsed = parseJsonWithInfinity(reader.result as string)
        store.setDumpContent(parsed);
        open.value = false;
      } catch (error) {
        console.error('Failed to parse dump file:', error)
      }
    }

    reader.readAsText(file.value);
}

defineExpose({show});
</script>

<template>
    <v-dialog
      v-model="open"
      max-width="90%"
    >
        <v-card title="Upload Dump">
            <v-card-text>
                <v-file-input
                    v-model="file"
                    density="compact"
                    variant="outlined"
                    label="Upload dump file"
                    accept=".json">
                </v-file-input>
            </v-card-text>

            <v-card-actions class="mx-2">
                <div class="d-flex flex-row align-end justify-end ga-2">
                    <v-spacer></v-spacer>

                    <v-btn
                        class="ms-auto"
                        text="Cancel"
                        @click="open = false"
                    ></v-btn>

                    <v-btn
                        class="ms-auto"
                        text="Upload"
                        variant="tonal"
                        :disabled="!file"
                        @click="uploadFile"
                    ></v-btn>
                </div>
            </v-card-actions>
        </v-card>
    </v-dialog>
</template>