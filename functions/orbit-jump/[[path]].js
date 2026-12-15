import { proxyRepo } from "../_lib/proxy.js";

export const onRequestGet = proxyRepo("orbit-jump");
export const onRequestHead = onRequestGet;
