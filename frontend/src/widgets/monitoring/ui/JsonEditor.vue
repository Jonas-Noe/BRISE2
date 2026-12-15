<script setup lang="ts">
import { ref, watch } from 'vue';

const model = defineModel();
const props = defineProps({
    title: {
        type: String,
        required: true
    },
    required: {
        type: Boolean,
        default: false
    }
});

const validationRules = ref([
    (v:string) => v.length !== 0 || "Description must not be emtpy",
    (v:string) => isJsonValid(v)
]);

function isJsonValid(s:string) {
    try {
        JSON.parse(s);
        return true;
    } catch (error) {
        return String(error);
    }
}

</script>

<template>
    <v-textarea
        :label="title"
        v-model="model"
        variant="outlined"
        validate-on="blur"
        :rules="validationRules"
    />
</template>