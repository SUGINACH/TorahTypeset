import { inflateSync } from 'fflate';
export function inflateRawSync(data, opts) {
  const out = inflateSync(new Uint8Array(data));
  if (opts && opts.maxOutputLength != null && out.length > opts.maxOutputLength) throw new RangeError('output too large');
  return Buffer.from(out);
}
