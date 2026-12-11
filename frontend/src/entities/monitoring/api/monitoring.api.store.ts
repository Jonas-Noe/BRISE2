import { stompClient } from '../../../shared/api/stomp.client'
import { RxStompRPC } from '@stomp/rx-stomp'
import { firstValueFrom } from 'rxjs';
import { stringifyWithInfinity, parseJsonWithInfinity } from '../../../shared/lib'

const rxStompRPC = new RxStompRPC(stompClient);

export async function requestMonitoringData(): Promise<object> {
    const myServiceEndPoint = '/queue/monitor_rpc_queue';
    const request = stringifyWithInfinity({ "event_type": "request_data" })
    const headers = { "body_type": "json", "x-message-ttl": "3000" }

    console.log('Request monitoring data...');

    const response = await firstValueFrom(rxStompRPC.rpc({ destination: myServiceEndPoint, body: request, headers }));
    const object = parseJsonWithInfinity(response.body);

    //console.log("Got back from rpc:", response, object);
    return object;
}


// namespace export for importing functions all at once
export const MainClientApi = {
    sendHello: requestMonitoringData
}