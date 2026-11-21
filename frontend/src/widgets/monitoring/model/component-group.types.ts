import type { MonitorData } from "../../../entities/monitoring/model/monitoring.types"

export type ComponentGroup2 = {
    [parentFullKey:string]: {
        parent: MonitorData,
        [level: number]: MonitorData[]
    }
}

export class ComponentGroup {
    parent:MonitorData;
    levels:{[key:number]: MonitorData[]}

    constructor(parent: MonitorData, levels:{[key:number]: MonitorData[]}) {
        this.parent = parent;
        this.levels = levels;
    }

    
}