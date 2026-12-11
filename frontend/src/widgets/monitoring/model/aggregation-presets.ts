import type { MonitorData, MonitoringData } from "../../../entities/monitoring/model/monitoring.types";
import { parseAttributeJson } from "../../../shared/lib/parseJsonWithInfinity";
import { AggregationBuilder } from "./aggregation";

export const AGGREGATION_PRESETS = [
    new AggregationBuilder("General", ["General:ATTR:CPU", "General:ATTR:Memory"], "CPU Memory comparisson"),
    new AggregationBuilder("Predictor.Model*", ["Predictor.Model*.Surrogate*:ATTR:feature_name"], "Surrogate Types", "list"),
    /*new AggregationBuilder("Predictor.Model*", ["Predictor.Model*.CompositeSurrogate*:ATTR:surrogate_description"], "Used Composite Surrogates", "plot_scatter", null, (a) => {
        const data = new Array<Object>();

        for (const m of a.monitors) {
            // Filter unused surrogates
            if (m.attributes["used"].values.slice().pop()?.value !== true) {
                continue;
            }

            const values = m.attributes["surrogate_description"].values.slice().map(i => Object.keys(parseAttributeJson(i.value)).join(", "));

            data.push({
                x: m.attributes["surrogate_description"].values.slice().map(i => i.timestamp),
                y: values,
                name: m.full_key,
                type: "scatter",
            });
        }
        
        return data;
    })*/
    new AggregationBuilder("Predictor.Model*", ["Predictor.Model*:ATTR:surrogate_description"], "Created Surrogates", "plot_scatter",
        {margin: { l: 0, r: 0, b: 0, t: 10},
            xaxis: {
                showgrid: false,
                automargin: true,
                type: 'date',
            },
            yaxis: {
                autorange: true,
                showgrid: false,
                automargin: true
            }
        },
        (a) => {
            const data = new Array<Object>();

            for (const m of a.monitors) {
                if (!("created_surrogates_descriptions_and_objectives_and_optimizer_descriptions" in m.attributes)) {
                    continue;
                }
                const attr = m.attributes["created_surrogates_descriptions_and_objectives_and_optimizer_descriptions"].values.filter(i => i.value !== "[]");
                const newAttr = [];
                
                for (const i of attr) {
                    for (const e of i.value) {
                        newAttr.push({value: getSurrogateName(e["Surrogate"]), timestamp: i.timestamp});
                    }
                }
            
                const yValues = newAttr.map(i => i.value);
                if (yValues.length === 0) {
                    continue;
                }

                data.push({
                    x: newAttr.map(i => i.timestamp),
                    y: yValues,
                    name: m.full_key,
                    mode: "markers",
                    type: "scatter",
                    marker: {
                        color: yValues.map(v => yValues.indexOf(v)),
                    }
                });
            }

            return data;
        },
        (d:MonitoringData, m:MonitorData|null) => m ? isMultiObjectiveType("DynamicCompositional", m) : true
    ),

    new AggregationBuilder(
        "Predictor.Model*", ["Predictor.Model*:ATTR:surrogate_description"],
        "Created Surrogates", "plot_bar",
        {margin: { l: 0, r: 0, b: 0, t: 10},
            xaxis: {
                showgrid: false,
                automargin: true,
            },
            yaxis: {
                autorange: true,
                showgrid: false,
                automargin: true
            }
        },
        (a) => {
            const data = new Array<Object>();

            for (const m of a.monitors) {
                if (!("created_surrogates_descriptions_and_objectives_and_optimizer_descriptions" in m.attributes)) {
                    continue;
                }

                const attr = m.attributes["created_surrogates_descriptions_and_objectives_and_optimizer_descriptions"].values.filter(i => i.value !== "[]");
                const newAttr = {} as {[x:string]: number};
                
                for (const i of attr) {
                    for (const e of i.value) {
                        const key = getSurrogateName(e["Surrogate"]);
                        newAttr[key] = key in newAttr ? newAttr[key] + 1 : 1;
                    }
                }
            
                const xValues = Object.keys(newAttr);
                if (xValues.length === 0) {
                    continue;
                }

                data.push({
                    x: xValues,
                    y: Object.values(newAttr),
                    name: m.full_key,
                    type: "bar",
                    marker: {
                        color: xValues.map(v => xValues.indexOf(v))
                    }
                });
            }

            return data;
        },
        (d:MonitoringData, m:MonitorData|null) => m ? isMultiObjectiveType("DynamicCompositional", m) : true
    ),
    new AggregationBuilder("Predictor.Model*", ["Predictor.Model*:ATTR:validated_surrogates"], "Best Surrogate [Accuracy]", "plot_scatter",
        {
            margin: { l: 0, r: 0, b: 0, t: 10},
            xaxis: {
                showgrid: false,
                automargin: true,
                type: 'date',
            },
            xaxis2: {
                showgrid: false,
                automargin: true,
                type: 'date',
            },
            grid: {
                rows: 2,
                columns: 1,
                pattern: 'independent',
                roworder: 'bottom to top'
            },
            yaxis: {
                autorange: true,
                showgrid: false,
                automargin: true
            },
            yaxis2: {
                autorange: true,
                showgrid: false,
                automargin: true,
                side: "right"
            },
            showlegend: true,
            legend: {
                orientation: "h",
                y: -0.55,
                x: 0
            }
        },
        (a) => {
        const data = new Array<Object>();

        for (const m of a.monitors) {
            if (!("validated_surrogates" in m.attributes)) {
                continue;
            }

            const attr = [];
            
            for (const i of m.attributes["validated_surrogates"].values.filter(i => i.value !== "[]")) {
                const list = i.value;

                if (list === undefined || list.length === 0) {
                    continue;
                }

                attr.push({value: list[0]["score"], name: getSurrogateName(list[0]["description"]), timestamp: i.timestamp});
            }

            if (attr.length === 0) {
                continue;
            }

            const yValues = attr.map(i => i.name);

            data.push({
                x: attr.map(i => i.timestamp),
                y: yValues,
                name: m.full_key,
                mode: "markers",
                type: "scatter",
                marker: {
                    color: yValues.map(v => yValues.indexOf(v)),
                }
            });

            data.push({
                x: attr.map(i => i.timestamp),
                y: attr.map(i => i.value),
                xaxis: "x2",
                yaxis: "y2",
                name: m.full_key + " Scores",
                type: "scatter",
            });
        }

        return data;
    }).setHeight(300)
];

function getSurrogateName(desc:any) {
    if ("Instance" in desc) {
        return Object.keys(desc["Instance"])[0];
    }

    return Object.keys(desc).join(", ");
}

function isMultiObjectiveType(type:string|null, model:MonitorData) {
    if (!("model_description" in model.attributes)) {
        return false;
    }

    const values = model.attributes["model_description"].values;

    if (values.length === 0) {
        return false;
    }

    const desc = parseAttributeJson(values[values.length - 1].value);
    if (!("MultiObjectiveHandling" in desc)) {
        return type === null ? true : false;
    }
    
    return type === null ? false : type in desc["MultiObjectiveHandling"]["SurrogateType"];
}