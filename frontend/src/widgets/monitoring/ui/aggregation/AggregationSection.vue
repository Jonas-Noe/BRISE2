<script setup lang="ts">
import { computed } from 'vue';
import { Aggregation } from '../../model/aggregation.ts';
import AggregationUI from './AggregationUI.vue';

const props = defineProps({
    aggregations: {
        type: Array<Aggregation>,
        required: true
    }
});

const chartAggregations = computed(() => {
    return props.aggregations.filter(a => a.visualType.startsWith("plot_"));
});

const noChartAggregations = computed(() => {
    return props.aggregations.filter(a => !a.visualType.startsWith("plot_"));
});

</script>

<template>
    <div v-if="chartAggregations.length + noChartAggregations.length > 0">
        <div class="d-flex justify-space-between align-center">
            <h3 class="mb-2">Overviews</h3>
            <!--<v-btn icon="mdi-cog" variant="plain"></v-btn>-->
        </div>
        
        <v-row class="mb-2" v-if="chartAggregations.length > 0">
            <template v-for="agg, i in chartAggregations" :key="'aggr-chart-' + i">
                <v-col cols="2" class="col-wrap">
                    <AggregationUI
                        :aggregation="agg"
                    />
                </v-col>
                
            </template>
        </v-row>
        <template v-for="agg, i in noChartAggregations" :key="'aggr-no-chart-' + i">
            <v-row class="mb-3 mt-0 px-3">
                <AggregationUI
                    :aggregation="agg"
                />
            </v-row>
        </template>
    </div>
</template>

<style scoped>
    h3 {
        text-align: left;
    }

    .col-wrap {
        flex: 1 1 50%; 
        
        max-width: 100% !important;
    }
</style>