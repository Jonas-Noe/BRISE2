import { computed, nextTick, ref } from 'vue'
import { defineStore } from 'pinia'
import { stompClient } from '../../../shared/api/stomp.client'
import { parseJsonWithInfinity, stringifyWithInfinity } from '../../../shared/lib'
import { requestMonitoringData } from '../api/monitoring.api.store'
import type { RxStompState } from '@stomp/rx-stomp'
import { MonitoringDataTree, type MonitorData, type MonitoringData } from './monitoring.types'
import { watch } from 'vue'

type Event = {
   type:String,
   obj_id:String,
   key:String,
   name?:string,
   value?:string | Number | Boolean
} & {
  [key: string]: any;
};

export const useMonitoringStore = defineStore('monitoring', () => {
   const monitoringData = ref<MonitoringData>({});
   const monitoringDataTree = computed(() => {
      console.log("Recompute tree");
      if (Object.keys(monitoringData.value).length === 0) {
         return null;
      }

      return new MonitoringDataTree(monitoringData.value);
   });

   const openAggregationDialog = ref<(m:MonitorData|null) => void>((m) => {});
   const openReconfigurationDialog = ref<(m:MonitorData|null) => void>((m) => {});

   const isConnected = ref(false)
   async function connStateChanged(state:RxStompState) {
      isConnected.value = state === 1

      if (state === 1) {
         monitoringData.value = await requestMonitoringData() as MonitoringData;

         /*Object.keys(monitoringData.value).forEach(key => delete monitoringData.value[key]);
         Object.assign(monitoringData.value, data);*/

         console.log("Loaded initial data:", monitoringData.value);
      }
   }

   const listener = stompClient.watch('front_monitor_queue', { 'x-message-ttl': '1000' });
   const eventListeners:Record<string, Array<{callback:Function, obj_id:Number|null, key:String|null}>> = {}

   // Handles the front_monitor_queue and distributes received events
   function initMonitoring() {
      stompClient.connectionState$.subscribe(connStateChanged);
      
      console.log('initMonitoring called');
      listener?.subscribe((message: any) => {
         //console.log('MONITOR message received:', message)
         const body = parseJsonWithInfinity(message.body);
         _processEvent(body);
      });
   }

   function _processEvent(event:Event) {
      //console.log("Received event:", event);
      
      // Distribute to registered listeners
      // TODO: Check for remove!
      eventListeners[String(event.type)]?.forEach(l => {
         // Filter for correct component
         if ((l.key !== null && l.key != event.key)
            || (l.obj_id !== null && l.obj_id != event.obj_id)) {
            return;
         }

         l.callback(event);
      });

      // Handle combined events
      if (event.type == "combined") {
         event.events.forEach((e:Event) => {
            _processEvent(e);
         });
         return;
      }

      const o_id = String(event.obj_id);

      // Handle create event
      if (event.type === "create") {
         // Just replace is fine! Scenario:
         //    Get inital data (newer than whats in queue -> monitor already exists),
         //    get create event (same new data),
         //    get all other delayed events (only update (both))
         console.log("Create event:", event)
         monitoringData.value[o_id] = parseJsonWithInfinity(event.data);
         return;
      }

      if (!(o_id in monitoringData.value)) {
         console.error("Obj_id not in monitoring data");
         return;
      }

      // Update monitor data
      switch (event.type) {
         case "runtime":
            const runtimeEntry = {value: event.value, timestamp: event.timestamp};
            if (event.name in monitoringData.value[o_id].runtimes) {
               addToValueList(monitoringData.value[o_id].runtimes[event.name], runtimeEntry);
               break;
            }

            // Create runtime entry
            monitoringData.value[o_id].runtimes[event.name] = [runtimeEntry];
            break;

         case "attribute_change":
            const attrEntry = {value: event.value, timestamp: event.timestamp};
            if (event.name in monitoringData.value[o_id].attributes) {
               addToValueList(monitoringData.value[o_id].attributes[event.name].values, attrEntry);
               break;
            }

            // Create runtime entry
            monitoringData.value[o_id].attributes[event.name] = {value_type: event.value_type ? event.value_type : null, values: [attrEntry]};
            break;

         case "monitor_data_change":
            console.log("Event:", event)
            monitoringData.value[o_id][event.name] = event.value;
            break;
         default:
            console.error("Unhandled event type:", event.type);
            break;
      }
   }

   /**
    * Adds the entry to the value list and handes duplicates and out of order events
    * @param valueList 
    * @param entry 
    * @returns 
    */
   function addToValueList(valueList:{value: any, timestamp: number}[], entry:{value: any, timestamp: number}) {
      // First entry or last one was before new one (no error)
      if (valueList.length == 0 || valueList[valueList.length - 1].timestamp < entry.timestamp) {
         valueList.push(entry);
         return;
      }

      // Duplicate check
      if (valueList.find(e => e.value === entry.value && e.timestamp === entry.timestamp)) {
         console.warn("Value is a duplicate and will be ignored!");
         return;
      }
      
      // Reorder
      valueList.push(entry);
      valueList.sort((a, b) => a.timestamp - b.timestamp);
   }

   /**
    * Set the dump file content/montoring data. Will also stop the connecting process.
    * @param jsonObj Uploaded dump file as JSON object
    */
   function setDumpContent(jsonObj:Object) {
      stompClient.connectionState$.unsubscribe();
      monitoringData.value = {};
      
      nextTick(() => {
         monitoringData.value = jsonObj as MonitoringData;
      });
   }

   /**
    * Register callback for a special event
    * @param name Name of the event type
    * @param callback Callback function
    * @param obj_id Filter for given obj_id. Set to null to ignore.
    * @param key Filter for given key. Set to null to ignore.
    * @returns 
    */
   function onEvent(name:String, callback:Function, obj_id:number|null=null, key:string|null=null) {
      const l = eventListeners[String(name)]
      const listenerObj = {callback: callback, obj_id: obj_id, key: key};

      if (l) {
         l.push(listenerObj);
         return;
      }

      eventListeners[String(name)] = [listenerObj];
   }

   return { isConnected, initMonitoring, onEvent, setDumpContent, monitoringData, monitoringDataTree, openAggregationDialog, openReconfigurationDialog }
})