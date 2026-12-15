import { proxyRepo } from "../_lib/proxy.js";

export const onRequestGet = proxyRepo("orbitjump-privacy");
export const onRequestHead = onRequestGet;
