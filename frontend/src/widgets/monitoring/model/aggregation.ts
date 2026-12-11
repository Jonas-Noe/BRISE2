import type { MonitorData, MonitoringData } from "../../../entities/monitoring/model/monitoring.types";
import { matchesMonitorKeyPattern } from "../../../entities/monitoring/monitoring.utils";

export const AGGREGATION_VISUAL_TYPES = [
    {title: "Scatter/Line Plot", value: "plot_scatter"},
    {title: "List", value: "list"}];

export class AggregationBuilder {
    parentPattern:string
    aggregationData:string[]
    name:string|null
    visualType:string
    height:number
    layout:Object|null
    dataFn:((a:Aggregation) => Object[])|null
    createConditions:((data:MonitoringData, monitor:MonitorData|null) => boolean)|null

    aggregations:Aggregation[]

    constructor(parentPattern:string, aggregationData:string[],
        name:string|null=null, visualType:string="plot_scatter",
        layout:Object|null=null, dataFn:((a:Aggregation) => Object[])|null=null,
        createConditions:((data:MonitoringData, monitor:MonitorData|null) => boolean)|null=null,
        height:number = 200) {
        this.parentPattern = parentPattern;
        this.aggregationData = aggregationData;
        this.name = name;
        this.visualType = visualType;
        this.height = height;
        
        this.layout = layout;
        this.dataFn = dataFn;
        this.createConditions = createConditions;

        this.aggregations = [];
    }

    createConditionsMatch(monitoringData:MonitoringData, monitor:MonitorData|null) {
        if (!this.createConditions) {
            return true;
        }

        return this.createConditions(monitoringData, monitor);
    }

    isHolder(monitor:MonitorData) {
        return matchesMonitorKeyPattern(this.parentPattern, monitor.full_key);
    }

    createAggregation(parent:MonitorData|null, monitors:MonitorData[]) {
        const fullKey = parent ? parent.full_key : null;

        // Search for existing instances and update them
        const existing = this.aggregations.filter(a => a.parentFullKey === fullKey);
        if (existing.length === 1) {
            existing[0].updateMonitors(monitors);
            return existing[0];
        }

        if (existing.length > 1) {
            console.warn("Found multiple aggregations for one key! Remove old ones!");

            // Remove old aggregation (just in case)
            this.aggregations = this.aggregations.filter(a => a.parentFullKey !== fullKey);
        }        

        // Create new aggregation instance
        const agg = new Aggregation(fullKey, this.aggregationData, this.name, this.visualType, this.layout, this.dataFn, monitors, this.height);
        this.aggregations.push(agg);
        return agg;
    }

    // Builder methods
    setDataFunction(dataFn:(a:Aggregation) => Object[]) {
        this.dataFn = dataFn;
        return this;
    }

    setHeight(height:number) {
        this.height = height;
        return this;
    }
}

export class Aggregation {
    parentFullKey:string|null
    attributes:string[]
    runtimes:string[]
    includePatterns: String[]
    name:string|null
    visualType:string
    height:number
    layout:Object|null
    dataFn:((a:Aggregation) => Object[])|null

    monitors:MonitorData[]

    /* Demo key parsing:
        TYPE_REGION
        Predictor.Model_attr... -> targets all models
        Predictor.Model_1_*.attr -> targets Model_1 for all regions
        Predictor.Model_*_REGION -> all models for that region
    */

    constructor(parentFullKey:string|null, aggregationData:string[],
        name:string|null, visualType:string,
        layout:Object|null, dataFn:((a:Aggregation) => Object[])|null,
        monitors:MonitorData[], height:number) {
        this.parentFullKey = parentFullKey;
        this.name = name;
        this.visualType = visualType;
        this.height = height;
        this.attributes = aggregationData.filter(i => i.includes(":ATTR:")).map(i => i.split(":ATTR:").pop());
        this.runtimes = aggregationData.filter(i => i.includes(":RUN:")).map(i => i.split(":RUN:").pop());

        const patterns = new Set<String>();
        for(const pattern of aggregationData.map(i => i.split(":ATTR:").shift()?.split(":RUN:").shift())) {
            if(!pattern) {
                continue;
            }

            patterns.add(pattern);
        }

        this.includePatterns = new Array<String>(...patterns);

        this.layout = layout;
        this.dataFn = dataFn;

        this.monitors = [];

        this.updateMonitors(monitors);
    }

    updateMonitors(monitors:MonitorData[]) {
        this.monitors = [];

        for(const m of monitors) {
            // Only accept child monitors
            if (this.parentFullKey !== null && !m.full_key.startsWith(this.parentFullKey)) {
                continue;
            }

            if (!this.includePatterns.find(i => matchesMonitorKeyPattern(i.toString(), m.full_key))) {
                continue;
            }

            this.monitors.push(m);
        }
    }
}