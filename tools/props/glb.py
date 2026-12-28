# A small writer for models made of plain coloured triangles: no Blender needed.
#   m = Model(); g = m.part('lod0'); g.tri / g.quad / g.tube / g.box / g.lathe ... (material, points ...); m.save('x.glb', { 'leaf': (r, g, b, rough), ... })
# Metres, y up, z towards you. Colours as in the game's other models (linear 0..1).
import struct, json, math
class Part:
    def __init__(s): s.m = {}
    def buf(s, mat): return s.m.setdefault(mat, ([], [], []))
    def vert(s, mat, p, n):
        P, N, I = s.buf(mat); P.append(tuple(p)); N.append(tuple(n)); return len(P) - 1
    def ix(s, mat, *t): s.buf(mat)[2].extend(t)
    def tri(s, mat, a, b, c):
        n = norm(cross(sub(b, a), sub(c, a))); k = [s.vert(mat, q, n) for q in (a, b, c)]; s.ix(mat, *k)
    def quad(s, mat, a, b, c, d, n=None):
        n = n or norm(cross(sub(b, a), sub(d, a))); k = [s.vert(mat, q, n) for q in (a, b, c, d)]; s.ix(mat, k[0], k[1], k[2], k[0], k[2], k[3])
    def box(s, mat, lo, hi, skip=''):
        x0, y0, z0 = lo; x1, y1, z1 = hi; F = { 's': ((x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)), 'n': ((x1,y0,z0),(x0,y0,z0),(x0,y1,z0),(x1,y1,z0)), 'e': ((x1,y0,z1),(x1,y0,z0),(x1,y1,z0),(x1,y1,z1)), 'w': ((x0,y0,z0),(x0,y0,z1),(x0,y1,z1),(x0,y1,z0)), 't': ((x0,y1,z1),(x1,y1,z1),(x1,y1,z0),(x0,y1,z0)), 'b': ((x0,y0,z0),(x1,y0,z0),(x1,y0,z1),(x0,y0,z1)) }
        for k, q in F.items():
            if k not in skip: s.quad(mat, *q)
    # rings of n points around a line of points; r: radius at each
    def tube(s, mat, pts, r, n=10, cap=True, flat=None):
        rows = []; up = (0, 0, 1)
        for i, p in enumerate(pts):
            d = norm(sub(pts[min(i + 1, len(pts) - 1)], pts[max(i - 1, 0)])); u = norm(cross(up, d)) if abs(dot(up, d)) < .95 else norm(cross((1, 0, 0), d)); v = cross(d, u); row = []
            for k in range(n):
                a = k / n * math.tau; e = add(mul(u, math.cos(a)), mul(v, math.sin(a) * (flat or 1))); row.append(s.vert(mat, add(p, mul(e, r[i])), norm(add(mul(u, math.cos(a)), mul(v, math.sin(a) / (flat or 1))))))
            rows.append(row)
        for a, b in zip(rows, rows[1:]):
            for k in range(n): q = (k + 1) % n; s.ix(mat, a[k], a[q], b[q], a[k], b[q], b[k])
        if cap:
            for row, p, sg in ((rows[0], pts[0], -1), (rows[-1], pts[-1], 1)):
                P = s.buf(mat)[0]; d = norm(sub(pts[-1], pts[-2]) if sg > 0 else sub(pts[0], pts[1])); c = s.vert(mat, p, d); R = [s.vert(mat, P[k], d) for k in row]
                for k in range(n): q = (k + 1) % n; s.ix(mat, *((c, R[k], R[q]) if sg > 0 else (c, R[q], R[k])))
    # a profile [(radius, height)...] turned around the y axis through x, z
    def lathe(s, mat, prof, n=16, at=(0, 0, 0), sx=1, sz=1):
        rows = []
        for i, (r, y) in enumerate(prof):
            a, b = prof[max(i - 1, 0)], prof[min(i + 1, len(prof) - 1)]; t = (b[0] - a[0], b[1] - a[1]); l = math.hypot(*t) or 1; nr, ny = t[1] / l, -t[0] / l; rows.append([s.vert(mat, (at[0] + math.cos(k / n * math.tau) * r * sx, at[1] + y, at[2] + math.sin(k / n * math.tau) * r * sz), norm((math.cos(k / n * math.tau) * nr / sx, ny, math.sin(k / n * math.tau) * nr / sz))) for k in range(n)])
        for a, b in zip(rows, rows[1:]):
            for k in range(n): q = (k + 1) % n; s.ix(mat, a[k], b[k], b[q], a[k], b[q], a[q])
def add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def mul(a, k): return (a[0] * k, a[1] * k, a[2] * k)
def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def norm(a): l = math.sqrt(dot(a, a)) or 1; return mul(a, 1 / l)
class Model:
    def __init__(s): s.parts = []
    def part(s, name): p = Part(); s.parts.append((name, p)); return p
    def save(s, path, mats):
        bin = bytearray(); views = []; acc = []; meshes = []; nodes = []; M = list(mats)
        def put(data, target, comp, typ, count, mm=None):
            while len(bin) % 4: bin.append(0)
            views.append({ 'buffer': 0, 'byteOffset': len(bin), 'byteLength': len(data), 'target': target }); bin.extend(data); a = { 'bufferView': len(views) - 1, 'componentType': comp, 'count': count, 'type': typ }
            if typ == 'VEC3' and comp == 5120: a['normalized'] = True; views[-1]['byteStride'] = 4
            if mm: a['min'], a['max'] = mm
            acc.append(a); return len(acc) - 1
        for name, p in s.parts:
            pr = []; n = 0
            for mat, (P, N, I) in p.m.items():
                n += len(I) // 3; pos = put(b''.join(struct.pack('<3f', *q) for q in P), 34962, 5126, 'VEC3', len(P), ([min(q[k] for q in P) for k in range(3)], [max(q[k] for q in P) for k in range(3)])); nr = put(b''.join(struct.pack('<4b', *(max(-127, min(127, round(v * 127))) for v in q), 0) for q in N), 34962, 5120, 'VEC3', len(N)); big = len(P) > 65535; ix = put(struct.pack(f'<{len(I)}{"I" if big else "H"}', *I), 34963, 5125 if big else 5123, 'SCALAR', len(I)); pr.append({ 'attributes': { 'POSITION': pos, 'NORMAL': nr }, 'indices': ix, 'material': M.index(mat) })
            nodes.append({ 'name': name, 'mesh': len(meshes) }); meshes.append({ 'name': name, 'primitives': pr }); print(name, n, 'triangles')
        j = { 'asset': { 'version': '2.0', 'generator': 'Parallel Lives' }, 'extensionsUsed': ['KHR_mesh_quantization'], 'extensionsRequired': ['KHR_mesh_quantization'], 'scene': 0, 'scenes': [{ 'nodes': list(range(len(nodes))) }], 'nodes': nodes, 'meshes': meshes, 'materials': [{ 'name': k, 'doubleSided': len(v) > 4 and bool(v[4]), 'pbrMetallicRoughness': { 'baseColorFactor': [*v[:3], 1], 'roughnessFactor': v[3], 'metallicFactor': v[5] if len(v) > 5 else 0 } } for k, v in mats.items()], 'accessors': acc, 'bufferViews': views, 'buffers': [{ 'byteLength': len(bin) }] }
        t = json.dumps(j, separators=(',', ':')).encode(); t += b' ' * (-len(t) % 4)
        while len(bin) % 4: bin.append(0)
        open(path, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(t) + len(bin)) + struct.pack('<I4s', len(t), b'JSON') + t + struct.pack('<I4s', len(bin), b'BIN\0') + bin); print(path, 28 + len(t) + len(bin), 'bytes')
