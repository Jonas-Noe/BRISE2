<script setup lang="ts">
import { ref, computed } from 'vue'

const props = defineProps({
    name: {
        type: String,
        required: true
    },
    valueHistory: {
        type: Array<{value: string, timestamp: number}>,
        required: true
    },
    underline: {
        type: Boolean,
        required: false,
        default: true
    },
    unit: {
        type: String,
        required: false,
        default: ""
    },
    valueProcessing: {
        type: Function,
        required: false,
        default: (a:any) => String(a)
    }
});

// Current value
const currentValue = computed(() => {
    return props.valueHistory[props.valueHistory.length - 1];
});

const reversedHistory = computed(() => {
    return props.valueHistory.slice().reverse();
});

function formatTimestamp(t:number) {
    return new Date(t).toLocaleString();
}

</script>

<template>
    
    <v-tooltip interactive content-class="pa-0 rounded-xl" rounded color="var(--bg)" :disabled="valueHistory.length <= 1">
        <template v-slot:activator="{ props }">
            <!--<p>{{ name + ': ' }}-->
            <span
                v-bind="props"
                :class="{'text-decoration-underline': underline, 'cursor-pointer': valueHistory.length > 1}"
            >
                {{ valueProcessing(currentValue.value) }} {{ unit }}
            </span>
            <!--</p>-->
        </template>

        <v-list lines="one" elevation="4" rounded="lg" class="ma-0 pa-0">
            <v-virtual-scroll
                :max-height="300"
                :items="reversedHistory"
            >
                <template v-slot:default="{ item }">
                    <v-list-item
                        :title="valueProcessing(item.value)"
                        :subtitle="formatTimestamp(item.timestamp)"
                    />
                </template>
            </v-virtual-scroll>
        </v-list>
    </v-tooltip>
</template>

<style lang="css" scoped>
    p {
        text-align: left;
    }

    .no-padding {
        padding: 0 !important;
    }
</style>