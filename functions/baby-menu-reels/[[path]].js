import { proxyRepo } from "../_lib/proxy.js";

export const onRequestGet = proxyRepo("baby-menu-reels");
export const onRequestHead = onRequestGet;
