# SPDX-License-Identifier: GPL-3.0-or-later
# HJT FBX+ - Advanced FBX & Game Asset Importer
# Copyright (C) 2026 HJT Studio

#environment / map sized fbx -> a few smaller fbx files that blender imports one by one. the python
# importer builds the WHOLE file as python objects before making a single mesh, so a 900 MB city
#needs like 6x that in ram n freezes blender for minutes w no way out. per chunk = lower peak,
#progress, n esc works between chunks
#
#rules so nothing breaks:
#  - a model always stays w its geometry, its node attribute n its deformers. two models sharing
#    one mesh (instances) stay together too
#  - parents dont glue chunks together (one "Map_Root" empty would make the whole city 1 chunk lol).
#    every chunk gets ghost copies of the ancestors it needs, just the transform, no mesh, n the
#    pipeline folds the ghosts back into the real ones after import
#  - materials/textures/videos r copied into every chunk that uses them, pipeline merges the dupes
#    back after import (same uid stamp = same material)
#  - skins, bind poses n animation stay whole, the pipeline doesnt chunk those files at all

from __future__ import annotations

from .elements import FbxArray, FbxNode
from . import binary as _binary

_STRUCT = frozenset((b"Model", b"Geometry", b"NodeAttribute", b"Deformer"))
_SHARED = frozenset((b"Material", b"Texture", b"Video", b"LayeredTexture", b"Implementation", b"BindingTable"))


def chunkable(doc):
    #-> (ok, why not)
    if doc.is_v6:
        return False, "FBX 6"
    if doc.objects_of(b"Deformer", b"Skin"):
        return False, "skinned meshes"
    if doc.objects_of(b"AnimationCurveNode") or doc.objects_of(b"AnimationCurve"):
        return False, "animation"
    return True, ""


def _node_bytes(node):
    raw = node.raw_children
    total = 0
    for p in node.props:
        if isinstance(p, FbxArray):
            total += p.payload_size()
        elif isinstance(p, (bytes, bytearray)):
            total += len(p)
    if raw is not None:
        return total + raw[2] - raw[1]
    for c in node.children:
        total += _node_bytes(c)
    return total


def plan_chunks(doc, target_bytes=48 * 1024 * 1024, max_models=600):
    #-> list of uid sets (structural objects only). 1 entry = not worth splitting
    objs = doc.objects
    parent = {}

    def find(u):
        root = u
        while parent.get(root, root) != root:
            root = parent[root]
        while parent.get(u, u) != root:
            parent[u], u = root, parent[u]
        return root

    order = [u for u, o in objs.items() if o.cls in _STRUCT]
    for u in order:
        parent[u] = u
    for c in doc.connections:
        a, b = objs.get(c.child), objs.get(c.parent)
        if a is None or b is None or a.cls not in _STRUCT or b.cls not in _STRUCT:
            continue
        if a.cls == b"Model" and b.cls == b"Model":
            continue
        ra, rb = find(c.child), find(c.parent)
        if ra != rb:
            parent[ra] = rb
    comps = {}
    for u in order:
        comps.setdefault(find(u), []).append(u)
    chunks, cur, cur_b, cur_m = [], set(), 0, 0
    for members in comps.values():
        b = sum(_node_bytes(objs[u].node) for u in members if objs[u].cls == b"Geometry")
        m = sum(1 for u in members if objs[u].cls == b"Model")
        if cur and (cur_b + b > target_bytes or cur_m + m > max_models):
            chunks.append(cur)
            cur, cur_b, cur_m = set(), 0, 0
        cur.update(members)
        cur_b += b
        cur_m += m
    if cur:
        chunks.append(cur)
    return chunks


def _with_shared(doc, uids):
    #pull in every material/texture/video the chunk touches, through texture -> video etc
    out = set(uids)
    stack = list(uids)
    while stack:
        u = stack.pop()
        for c in doc.child_links(u):
            o = doc.objects.get(c.child)
            if o is not None and o.cls in _SHARED and c.child not in out:
                out.add(c.child)
                stack.append(c.child)
    return out


def _ghosts(doc, uids):
    #ancestor models (+ their node attribute so a ghost camera is still a camera) not in the chunk
    out = set()
    for u in uids:
        o = doc.objects[u]
        if o.cls != b"Model":
            continue
        p = doc.model_parent(u)
        while p is not None and p.uid not in uids and p.uid not in out:
            out.add(p.uid)
            out.update(a.uid for a in doc.children(p.uid, b"NodeAttribute"))
            p = doc.model_parent(p.uid)
    return out


def write_chunks(doc, chunks, paths, version, cancel=None):
    #doc must already be prepared (uids stamped). writes one binary fbx per chunk
    objects_node = doc.root.find(b"Objects")
    conns_node = doc.root.find(b"Connections")
    by_node = {id(o.node): u for u, o in doc.objects.items()}
    leftovers = {u for u, o in doc.objects.items() if o.cls not in _STRUCT and o.cls not in _SHARED}
    parsed = []
    for n in (conns_node.children if conns_node is not None else ()):
        if len(n.props) >= 3:
            parsed.append((n, n.props[1], n.props[2]))
    for i, (uids, path) in enumerate(zip(chunks, paths)):
        if cancel is not None and cancel.is_set():
            return False
        keep = _with_shared(doc, uids) | _ghosts(doc, uids)
        if i == 0:
            keep |= leftovers  #display layers, selection sets n co. go w the first chunk
        live = keep | {0, doc.root_uid}
        objs = [n for n in objects_node.children if by_node.get(id(n)) in keep or id(n) not in by_node]
        cons = [n for n, child, par in parsed if child in keep and par in live]
        top = []
        for n in doc.root.children:
            if n is objects_node:
                n = FbxNode(n.name, list(n.props), n.types, objs)
            elif n is conns_node:
                n = FbxNode(n.name, list(n.props), n.types, cons)
            top.append(n)
        _binary.write_binary_file(path, FbxNode(doc.root.name, list(doc.root.props), doc.root.types, top), version)
    return True
