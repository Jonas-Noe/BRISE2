import type { MonitoringData } from "../../../entities/monitoring/model/monitoring.types";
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
                    if ("Instance" in e["Surrogate"]) {
                        newAttr.push({value: Object.keys(e["Surrogate"]["Instance"])[0], timestamp: i.timestamp});
                        continue;
                    }

                    newAttr.push({value: Object.keys(e["Surrogate"]).join(", "), timestamp: i.timestamp});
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
    }),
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
                        if ("Instance" in e["Surrogate"]) {
                            const key = Object.keys(e["Surrogate"]["Instance"])[0];
                            newAttr[key] = key in newAttr ? newAttr[key] + 1 : 1;
                            continue;
                        }

                        const key = Object.keys(e["Surrogate"]).join(", ");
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
        }
    )
];