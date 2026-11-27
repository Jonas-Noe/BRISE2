
/*class MonitorData {
    obj_id: number;
    key: String;
    obj_class: String;
    active: boolean;
    attributes: Map<String, {value: any, timestamp:Number}>;
    runtimes: Map<String, {value: Number, timestamp:Number}>;

    constructor(obj_id:number, key:string, obj_class:string, active:boolean) {
        this.obj_id = obj_id;
        this.key = key;
        this.obj_class = obj_class;
        this.active = active;

        this.attributes = new Map<String, {value: any, timestamp:Number}>();
        this.runtimes = new Map<String, {value: Number, timestamp:Number}>();
    }

}*/

export type MonitorData = {
    obj_id: number;
    key: string;
    full_key: string,
    id_key:string,
    obj_class: string;
    active: boolean;
    region: string|null,
    comp_data: object,
    created: number,
    attributes: {[key: string]: {
        value_type: string|null,
        unit: string|null,
        values: {value: any, timestamp:number}[]}
    };
    runtimes: {[key: string]: {value: number, timestamp:number}[]};
}

export type MonitoringData = {
    [key: number]: MonitorData;
}

export class MonitoringDataTree {
    monitoringData:MonitoringData
    offsetLevel:number
    grouping:((m:MonitorData) => string)|null=null

    levels: {
        [level:number]: MonitorData[];
    }

    tree: {
        [key:string]: MonitorDataTreeEntry;
    }

    constructor(monitoringData:MonitoringData, rootElement:MonitorData|null=null, grouping:((m:MonitorData) => string)|null=null) {
        this.monitoringData = monitoringData;
        this.levels = {};

        this.offsetLevel = rootElement ? rootElement.key.split(".").length - 1 : 0;
        this.grouping = grouping;
        
        // Create levels, filter and group
        Object.values(monitoringData).forEach(m => {
            const level = (m.key.split(".").length - 1) - this.offsetLevel;

            // Filter higher level elements
            if (rootElement && !this.#isParent(rootElement, m)) {
                return;
            }

            if (!Object.keys(this.levels).includes(level.toString())) {
                this.levels[level] = [];
            }

            this.levels[level].push(m);
        });

        // Create tree
        this.tree = {};
        for(let [l, m] of this.levelIterator()) {
            this.#insertIntoTree(m);
        }
    }

    /**
     * 
     * @param monitor 
     * @returns The key of the monitor handling also grouping.
     */
    #getKey(monitor:MonitorData) {
        return this.grouping ? this.grouping(monitor) : monitor.id_key.toString();//Old: monitor.key + "_" + monitor.region + "_" + monitor.obj_id;
    }

    #insertIntoTree(monitor:MonitorData, parent:MonitorDataTreeEntry|null=null) {
        const targetLevel = (monitor.key.split(".").length - 1) - this.offsetLevel;
        const key = this.#getKey(monitor);

        // Root level
        if (targetLevel === 0) {
            this.#insertOrAppend(key, monitor, 0, null);
            return;
        }
        
        // Insert
        if (parent !== null && (parent.level + 1 === targetLevel)) {
            if (parent === null) {
                console.error("Parent is null. Should never happen! Monitor:", monitor, ", Target level:", targetLevel);
                return;
            }

            this.#insertOrAppend(key, monitor, targetLevel, parent);
            return;
        }

        // Search for parent
        for (const entry of Object.values(parent === null ? this.tree : parent.children)) {
            if (this.#anyParent(entry.monitors, monitor)) {
                this.#insertIntoTree(monitor, entry);
                return;
            }
        }

        // No parent found -> insert as root
        if (parent === null) {
            this.#insertOrAppend(key, monitor, 0, null);
            console.warn("Unable to find parent for", monitor, ". Insert as root element!");
            return;
        }

        console.error("Unable to insert", monitor, "no parent found but target level not reached!");
        return;
    }

    #insertOrAppend(key:string, monitor:MonitorData, level:number, parent:MonitorDataTreeEntry|null) {
        // Root element
        if (!parent) {
            if (key in this.tree) {
                this.tree[key].monitors.push(monitor);
                return;
            }

            this.tree[key] = new MonitorDataTreeEntry(key, monitor, level);
            return;
        }

        // Insert into parent
        if (key in parent.children) {
            parent.children[key].monitors.push(monitor);
            return;
        }

        parent.children[key] = new MonitorDataTreeEntry(key, monitor, level);
    }

    #anyParent(parents:MonitorData[], monitor:MonitorData) {
        return parents.find(m => this.#isParent(m, monitor)) !== undefined;
    }

    #isParent(parent:MonitorData, monitor:MonitorData) {
        //return monitor.key.startsWith(parent.key) && (parent.region === null || parent.region === monitor.region)
        return monitor.id_key.startsWith(parent.id_key);
    }

    createSubtree(nodeParent:MonitorData) {
        return new MonitoringDataTree(this.monitoringData, nodeParent, this.grouping);
    }

    /**
     * Returns all MonitorDataTreeEntry instances in depth first order
     */
    * treeIterator(): Generator<MonitorDataTreeEntry> {
        for (const node of Object.values(this.tree)) {
            yield * node.nodeIterator();
        }
    }

    /**
     * Returns all elements from all levels in sequence based on their level
     */
    * levelIterator(): Generator<[number, MonitorData]> {
        for (let level = 0; level < Object.keys(this.levels).length; level++) {
            const levelElements = this.levels[level];

            for (let i = 0; i < levelElements.length; i++) {
                yield [level, levelElements[i]];   
            }
        }
    }

    getEntry(monitor:MonitorData) {
        for (const n of this.treeIterator()) {
            if (n.monitors.includes(monitor)) {
                return n;
            }
        }

        throw new Error("Monitor not in tree!");
    }
}

export type TreeViewItem = {
    id: string,
    title: string,
    prependIcon?: string,
    children?: TreeViewItem[],
    treeEntry?:MonitorDataTreeEntry,
    targetType?:string,          // Type of target: attribute/runtime
    targetName?:string,          // Name of the target value: i.e. CPU
}

export type TreeLike = {
    children?: TreeLike[];
    [key:string|number]: any
}

export class MonitorDataTreeEntry {
    key:string
    groupKey:string
    monitors: MonitorData[]
    level: number
    children: {
        [key:string]: MonitorDataTreeEntry
    }
    [key:string]: any

    constructor(key:string, monitor:MonitorData|null, level:number) {
        this.key = key;
        this.groupKey = monitor ? monitor.full_key : "";
        this.monitors = monitor ? [monitor] : [];
        this.level = level;
        this.children = {};
    }

    * nodeIterator(_node:MonitorDataTreeEntry|null=null): Generator<MonitorDataTreeEntry> {
        const n = _node !== null ? _node : this;
        yield n;

        for (const c of Object.values(n.children)) {
            yield * this.nodeIterator(c);
        }
    }

    getMonitor() {
        if (this.monitors.length !== 1) {
            throw new Error("Unable to return parent of " + this.key + " Monitors: " + this.monitors.length);
        }

        return this.monitors[0];
    }

    /**
     * Returns an object with the group keys and the corresponding children
     */
    getGroupedChildren() {
        const groups = {} as {[groupKey:string]: MonitorDataTreeEntry[]};
        for (const child of Object.values(this.children)) {
            if (child.groupKey in groups) {
                groups[child.groupKey].push(child);
                continue;
            }

            groups[child.groupKey] = [child];
        }

        return groups;
    }

    /**
     * Copy the node without any extra attributes
     */
    copy() {
        const copy = new MonitorDataTreeEntry(this.key, null, this.level);
        copy.monitors = this.monitors;
        copy.children = this.children;
        return copy;
    }
}