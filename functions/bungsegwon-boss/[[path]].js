import { proxyRepo } from "../_lib/proxy.js";

export const onRequestGet = proxyRepo("bungsegwon-boss");
export const onRequestHead = onRequestGet;
