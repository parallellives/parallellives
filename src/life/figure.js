// Reads a figure (assets/people/<id>.bin, written by tools/people): its bones and its three levels of detail as plain arrays.
export function parse(buf) {
  const hl = new Uint32Array(buf, 0, 1)[0], info = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, hl))), o0 = 4 + hl;
  const lods = info.lods.map(L => {
    const at = (T, k, n) => new T(buf.slice(o0 + L.o[k], o0 + L.o[k] + n * T.BYTES_PER_ELEMENT)), p16 = at(Uint16Array, 0, L.v * 3), pos = new Float32Array(L.v * 3), n3 = at(Int8Array, 2, L.v * 3), nor = new Int8Array(L.v * 4);
    for (let i = 0; i < L.v * 3; i++) pos[i] = p16[i] / 65535 * L.sc + L.lo[i % 3];
    for (let i = 0; i < L.v; i++) for (let k = 0; k < 3; k++) nor[i * 4 + k] = n3[i * 3 + k];
    // i: how many corners belong to the solid part and how many to the loose strands of hair, which come after them
    return { v: L.v, i: L.i, pos, uv: at(Uint16Array, 1, L.v * 2), nor, joint: at(Uint8Array, 3, L.v * 4), weight: at(Uint8Array, 4, L.v * 4), index: at(Uint16Array, 5, L.i[0] + L.i[1]) };
  });
  return { bones: info.bones, lods };
}
