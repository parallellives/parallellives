// The stalls in the streets of Bengaluru: tea, tender coconuts, flowers, juice, chaat and dosa, where people really stop for them. What they look like and what they sell: things.js.
// The places come from tools/map/stalls.mjs, which looks for room beside a street: [kind, x, z, which way it looks]
import { stall } from './things.js';
export const AT = [
  ['tender', 1242.7, -443.1, 2.896], ['juice', 1359.8, -324.6, -0.237], ['tea', 1368.5, -322.5, -0.237], // mg
  ['juice', 1360.5, -59.8, 2.484], ['chaat', 1340.9, -48.5, 1.537], // brigade
  ['tea', 1041.4, -379.1, -1.753], ['chaat', 1039.7, -370.3, -1.753], ['flower', 1043.4, -413.4, -1.791], // church
  ['chaat', 1475, -1187.6, -0.36], ['tender', 1492, -1217.8, 1.402], ['juice', 1461.6, -1113.7, 2.672], // commercial
  ['tender', 5068.4, -40.3, -3.127], ['chaat', 5068.2, -53.1, 0.015], ['tea', 5077.2, -53.2, 0.015], // indiranagar
  ['chaat', 2303.4, 4064.9, 2.151], ['tea', 2312, 4052.1, -0.991], ['dosa', 2292.5, 4048.1, 2.133], ['juice', 2316.9, 4059.7, -0.991], // koramangala
  ['tea', 5221.5, 6638, -1.611], ['dosa', 5221, 6650, -1.611], ['tender', 5208.5, 6643.5, 1.531], // hsr
  ['tender', -233.3, -376.7, 0.266], ['juice', -242, -374.4, 0.266], ['chaat', -215.9, -381.5, 0.266], // cubbon
  ['tender', -313.1, -773.7, -2.326], // vidhana
  ['tender', -1005.3, 1963, 2.822], ['juice', -991.8, 1949.2, -0.336], ['flower', -1002.7, 1945.5, -0.319], // lalbagh
  ['chaat', 2514.8, -951, -0.641], ['tender', 2524, -942.4, -0.924], // ulsoor
  ['tender', -2212.3, -3991.5, -2.996], ['chaat', -2203.4, -3992.8, -2.996], // sankey
  ['flower', -2526.4, -3598.3, -1.548], ['flower', -2526.6, -3607.3, -1.548], ['kaapi', -2526.2, -3589.3, -1.548], ['tea', -2526.9, -3619.3, -1.548], // malleshwaram
  ['flower', -2564.9, 2872.3, -0.644], ['flower', -2555.3, 2879.5, -0.644], ['flower', -2566.7, 2820.7, 2.52], ['juice', -2549.7, 2832.9, 2.522], // gandhibazaar
  ['chaat', -1869.1, 2231.3, -1.066], ['dosa', -1873.5, 2223.5, -1.066], ['juice', -1880.8, 2209.9, -1.088], ['chaat', -1841.3, 2285.9, 2.42], ['kaapi', -1811.2, 2245.5, 1.581], // vvpuram
  ['chaat', -1159.5, 4641.2, -1.59], ['flower', -1159.3, 4629.2, -1.59], ['tender', -1159.7, 4650.2, -1.59], // jayanagar
  ['flower', -1865.6, 898.2, -1.665], ['flower', -1863.1, 877.8, -1.793], ['flower', -1879.9, 873.9, -1.259], ['flower', -1855.3, 863.9, 2.778], ['tea', -1876.8, 857.2, 2.886], ['tender', -1885.5, 855, 2.886], // market
  ['tea', -2588.6, -668, 1.539], ['tea', -2589.1, -652.5, 1.538], ['dosa', -2588.2, -680, 1.539], ['juice', -2562.6, -650.5, -1.614], // majestic
  ['tea', 3047.4, 6153.5, 0.891], ['tender', 3137.7, 6061.2, 1.459], // silkboard
  ['tea', -291, -7390.4, -0.07], ['tender', -293, -7407, -1.616], // hebbal
  ['tea', 2659.6, -7864.4, -1.594], ['dosa', 2632.6, -7882.2, 1.543], ['juice', 2633.2, -7893.4, 1.455], ['tea', 2632.3, -7873.2, 1.543], // manyata
  ['tea', 9357.5, 4898.8, 1.758], ['juice', 9384.6, 4911.3, -1.417], ['dosa', 9328.9, 4880.3, -2.712], // ecospace
  ['tea', 7284.4, 13432.6, -0.162], ['tender', 7272.6, 13430.6, -0.162], ['dosa', 7276.7, 13442.5, 2.98], // ecity
  ['tea', 16842.2, 116, 1.444], ['tender', 16843.3, 107.1, 1.444], // whitefield
];
// does one of them stand in front of this side of a house (o: its start, r: along it, n: outwards, w: how long, d: how deep the garden)? Then the garden has no wall there: houses.js
export const before = (ox, oz, rx, rz, nx, nz, w, d) => AT.some(([, x, z]) => { const X = x - ox, Z = z - oz, u = X * rx + Z * rz, v = X * nx + Z * nz; return v > -1 && v < d + 4.5 && u > -3 && u < w + 3; });
export const standsNear = (x, z, d) => AT.some(q => Math.abs(q[1] - x) < d && Math.abs(q[2] - z) < d);
export const STREET = AT.map(([k, x, z, a], i) => ({ id: 'stall-' + i, x, z, *build(S) { stall(S, x, z, a, k); yield; } }));
