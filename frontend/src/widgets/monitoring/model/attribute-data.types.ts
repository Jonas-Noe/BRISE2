import type { MonitorData, MonitoringData } from "../../../entities/monitoring/model/monitoring.types"

export type AttributeData = {
    name:string,
    value:string,
    lastUpdated:string,
    value_type:string|null,
    unit:string|null,
    history: {value:any, timestamp:number}[]
    processingFn: (a:any) => any
}