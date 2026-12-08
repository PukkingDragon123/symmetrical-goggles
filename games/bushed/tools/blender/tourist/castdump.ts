import { castLook, castSpec } from '../../../src/humans/cast';
const ids = ['gerard', 'odile', 'doug', 'jojo', 'lucien', 'hollis', 'esko', 'megan'];
const out: Record<string, unknown> = {};
for (const id of ids) out[id] = { look: castLook(id), spec: castSpec(id) };
console.log(JSON.stringify(out));
