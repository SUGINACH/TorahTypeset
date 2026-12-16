import { sha256 } from '@noble/hashes/sha256';
import { bytesToHex } from '@noble/hashes/utils';
const enc = new TextEncoder();
function wrap(h) {
  return {
    update(data, e) {
      h.update(typeof data === 'string'
        ? (e && e !== 'utf8' && e !== 'utf-8' ? new Uint8Array(Buffer.from(data, e)) : enc.encode(data))
        : new Uint8Array(data.buffer, data.byteOffset, data.byteLength));
      return this;
    },
    copy() { return wrap(h.clone()); },
    digest(e) { const out = h.digest(); return e === 'hex' ? bytesToHex(out) : Buffer.from(out); },
  };
}
export function createHash(alg) {
  if (alg !== 'sha256') throw new Error('unsupported hash: ' + alg);
  return wrap(sha256.create());
}
