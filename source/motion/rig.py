"""Make sparse blink and gaze attributes for the existing uncompressed glTF.

All offsets are object-space displacements from the delivered mesh. The
original vertex order lets us use the parametric eye and scalp coordinates.
"""
from pathlib import Path
import hashlib
import json
import struct
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))
import sculpt as shape

MODEL = ROOT / "Avatar" / "Kai.glb"
CACHE = HERE / "cache"
UNIT = np.array([.000235, -.000235, .000235])
ORIGIN = np.array([0., 1120., 810.])


def blink(x, y):
    top, bottom, q = shape.eye(x)
    # Most of the motion comes from the upper tarsal plate. The corners
    # stay fixed, and the lower lid lifts slightly towards the upper one.
    f = .803 - .041 * q * q + .016 * q
    extent = (bottom - top) * shape.s(1., .81, np.abs(q))
    u = np.clip((y-top) / np.maximum(.15, bottom-top), 0., 1.)
    falloff = shape.s(34, 2, top-y) * shape.s(24, 2, y-bottom)
    return (f-u)*extent*falloff


def lids(pts):
    # The head has a fixed cylindrical parameterization from sculpt.head.
    t = np.linspace(-np.pi, np.pi, 701)
    heights = np.unique(np.r_[576+np.linspace(0, np.sqrt(46), 88, endpoint=False)**2,
                              np.arange(622, 860, 2.1), np.arange(860, 1412, 1.48),
                              np.arange(1412, 1569, 2.8), 1570, 1571.6, 1572])
    a, y = np.meshgrid(t - .495*np.sin(t), heights)
    assert pts.shape == (y.size, 3)
    x = shape.width(y)*np.sin(a)
    dy = blink(x, y) * (np.cos(a) > 0)
    dz = shape.eyeZ(x, y+dy) - shape.eyeZ(x, y)
    # The lid travels over the convex surface, then seats into the wet line.
    dz += .059*np.abs(dy)
    offset = shape.vec(0, dy, dz)*UNIT
    grid = pts.reshape(offset.shape).astype('d')
    # Recompute both normals in the same space to preserve the custom
    # normals already present on the open eye and the rest of the head.
    normal = lambda surface: -shape.surface(surface)
    dn = normal(grid + offset) - normal(grid)
    return np.concatenate((offset, dn), -1).reshape(-1, 6)


def ocular(pts, name):
    side = np.sign(pts[0, 0])
    if name == "Cornea":
        q, v = shape.grid((-.999, .999), (-.057, 1.058), 281, 95)
    else:
        q, v = shape.grid((-.969, .96), (0, 1), 196, 10)
    x = side*(140.5+.7*side+q*(67-1.4*side))
    top, bottom, _ = shape.eye(x)
    if name == "Cornea":
        return shape.vec(x, top+v*(bottom-top), q, v).reshape(-1, 4)
    dy = blink(x, bottom)
    dz = shape.eyeZ(x, bottom+dy)-shape.eyeZ(x, bottom) - 2.7*(1-q*q)
    return (shape.vec(0, dy, dz)*UNIT).reshape(-1, 3)


def lashes(pts):
    # 6 stations with a pair of vertices along each individual lash.
    fibers = (pts.reshape(-1, 6, 2, 3)/UNIT + ORIGIN)
    roots = np.mean(fibers[:, 0], 1)
    upper = len(fibers) == 84
    assert upper or len(fibers) == 61
    # Recover the original abscissa before the small asymmetric sculpt.
    x = roots[:, 0].copy()
    for _ in range(5):
        u = np.clip((np.abs(x)-148)/119, 0, 1)
        y = shape.eye(x)[0 if upper else 1]
        p = shape.asymmetry(shape.vec(x, y, shape.eyeZ(x, y)+4))
        x += roots[:, 0] - (p[:, 0] + 6.4*np.sign(x)*u*u*(3-2*u))
    y = shape.eye(x)[0 if upper else 1]
    dy = blink(x, y)
    dz = shape.eyeZ(x, y+dy) - shape.eyeZ(x, y) + .059*np.abs(dy)
    phi = (1.08 if upper else -.14)*shape.s(0, 11 if upper else 4, np.abs(dy))
    c, s = np.cos(phi)[:, None, None], np.sin(phi)[:, None, None]
    rel = fibers - roots[:, None, None, :]
    a, b = rel[..., 1], rel[..., 2]
    d = shape.vec(0., (c-1)*a+s*b+dy[:, None, None],
                  (c-1)*b-s*a+dz[:, None, None])
    return (d*UNIT).reshape(-1, 3)


def build():
    CACHE.mkdir(exist_ok=True)
    raw = MODEL.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    saved = json.loads((HERE.parent / "checks" / "delivery-sha256.json").read_text())
    if digest != saved["Kai.glb"]:
        raise ValueError("The GLB differs from the reviewed build. Verify the vertex order first.")
    size = struct.unpack_from('<I', raw, 12)[0]
    gltf = json.loads(raw[20:20+size])
    blob_start = 28 + size
    attrs = []
    with (CACHE / 'rig.bin').open("wb") as dest:
        for number, mesh in enumerate(gltf["meshes"]):
            name = mesh["name"]
            if not (name.startswith("Head") or name in {"Cornea", "Tear line", "Lashes"}):
                continue
            a = gltf["accessors"][mesh["primitives"][0]["attributes"]["POSITION"]]
            view = gltf["bufferViews"][a["bufferView"]]
            ofs = blob_start + view["byteOffset"] + a.get("byteOffset", 0)
            xyz = np.frombuffer(raw, '<f', int(a["count"])*3, ofs).reshape(-1, 3)
            if name.startswith("Head"):
                attr = lids(xyz)
            elif name == "Lashes":
                attr = lashes(xyz)
            else:
                attr = ocular(xyz, name)
            assert len(attr)==len(xyz) and np.isfinite(attr).all()
            # Sparse indices keep the lid weights small; the rest of the
            # head, neck, and groom remain exactly the original geometry.
            ix = np.flatnonzero(np.any(attr != 0, axis=1))
            attrs.append(dict(mesh=number, name=name, count=len(xyz), offset=dest.tell(),
                              components=attr.shape[1], active=len(ix)))
            dest.write(ix.astype('<u4').tobytes())
            dest.write(attr[ix].astype('<f4').tobytes())
    (CACHE/'rig.json').write_text(json.dumps(dict(model=digest, attrs=attrs), indent=2))
    print("GLB", digest, "motion attributes", (CACHE/'rig.bin').stat().st_size, flush=True)


if __name__ == '__main__':
    build()
