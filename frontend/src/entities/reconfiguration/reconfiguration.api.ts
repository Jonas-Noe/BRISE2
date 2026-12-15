import { stompClient } from '../../shared/api/stomp.client'
import { RxStompRPC } from '@stomp/rx-stomp'
import { firstValueFrom } from 'rxjs';
import { stringifyWithInfinity, parseJsonWithInfinity } from '../../shared/lib'

const rxStompRPC = new RxStompRPC(stompClient);

export async function requestReconfiguration(reconf:Array<Object>): Promise<{status:string, msg?:string}> {
    const myServiceEndPoint = '/queue/reconfiguration_rpc_queue';
    const request = stringifyWithInfinity(reconf);
    const headers = { "body_type": "json", "x-message-ttl": "3000" }

    console.log('Request reconfiguration...');

    const response = await firstValueFrom(rxStompRPC.rpc({ destination: myServiceEndPoint, body: request, headers }));
    const object = parseJsonWithInfinity(response.body);

    //console.log("Got back from rpc:", response, object);
    return object;
}


// namespace export for importing functions all at once
export const ReconfClientApi = {
    sendHello: requestReconfiguration
}