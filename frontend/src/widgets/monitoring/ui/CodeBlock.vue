<script setup lang="ts">
import { ref } from 'vue';
import { parseJsonWithInfinity } from '../../../shared/lib';
import { parseAttributeJson } from '../../../shared/lib/parseJsonWithInfinity';

const {code} = defineProps({
    code: {
        required: true
    }
});

const expanded = ref(false);

function beautifyCode(value:any) {
    if (value instanceof String || typeof(value) === "string") {
        try {
            return JSON.stringify(parseAttributeJson(value.toString()), null, 4);
        } catch (error) {
            //console.log("Error", error, value);
            return value;
        }
    }

    return JSON.stringify(value, null, 4);
}
</script>

<template>
    <div class="code-block rounded bg-grey-lighten-4 pa-2 position-relative" :class="[expanded ? 'expanded' : '']">
        <div class="settings">
            <v-btn
                :icon="expanded ? 'mdi-chevron-up' : 'mdi-chevron-down'"
                size="x-small"
                variant="text"
                class="px-4 mr-2 mt-2"
                @click="expanded = !expanded"
            ></v-btn>
            
        </div>
        <span :class="[expanded ? 'text-pre' : 'not-expanded']">{{ beautifyCode(code) }}</span>
    </div>
</template>

<style lang="css" scoped>
    .settings {
        display: flex;
        position: absolute;

        right: 0;
        top: 0;

        z-index: 100;
    }

    .code-block {
        display: flex;

        align-items: center;

        font-size: 0.6875rem;
        min-height: 2.55rem;
        max-height: 150px;
        overflow-y: auto;

        scrollbar-width: none;
        -ms-overflow-style: none;
    }

    .code-block::-webkit-scrollbar {
        display: none;
    }

    .expanded {
        max-height: fit-content;
    }

    .not-expanded {
        display: block;
        position: relative;
        width: calc(100% - 1.5rem);
        margin-top: auto;
        margin-bottom: auto;
    }
</style>