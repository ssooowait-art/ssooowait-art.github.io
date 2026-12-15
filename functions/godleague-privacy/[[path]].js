import { proxyRepo } from "../_lib/proxy.js";

export const onRequestGet = proxyRepo("godleague-privacy");
export const onRequestHead = onRequestGet;
