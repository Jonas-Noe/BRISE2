<script setup lang="ts">
import type { MonitorData, MonitoringData } from '../../../entities/monitoring/model/monitoring.types';

const props = defineProps({
    data: {
        type: Object as () => MonitorData|Object as () => MonitoringData,
        required: true
    },
    title: {
        type: String,
        required: false,
        default: "Monitoring Data"
    }
});
</script>

<template>
    <v-dialog max-width="100%">
        <template v-slot:activator="{ props: activatorProps }">
            <div class="d-inline-flex flex-row">
                <v-btn
                    v-bind="activatorProps"
                    text="Show Raw Data"
                    variant="tonal"
                ></v-btn>
            </div>
            
        </template>

        <template v-slot:default="{ isActive }">
            <v-card :title="title">
                <v-card-text>
                    <span class="text-pre-wrap">{{ JSON.stringify(data, null, 4) }}</span>
                </v-card-text>

                <v-card-actions>
                    <v-spacer></v-spacer>

                    <v-btn
                        text="Close"
                        @click="isActive.value = false"
                    />
                </v-card-actions>
            </v-card>
        </template>
    </v-dialog>
</template>