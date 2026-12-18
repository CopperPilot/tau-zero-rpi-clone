"""Compare exact filled polygons and connected copper in memory, without saving either state."""

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

import pcbnew as k


def signature(value):
    return hashlib.sha256(json.dumps(value, separators=(",", ":"), sort_keys=True).encode()).hexdigest()


def contour(chain):
    points = []
    for index in range(chain.PointCount()):
        p = chain.CPoint(index)
        points.append((p.x, p.y))
    # Disregard the choice of starting point. Preserve winding direction.
    first = min(points)
    return signature(min(points[i:] + points[:i] for i, p in enumerate(points) if p == first))


def examine(board):
    board.BuildConnectivity()
    graph = board.GetConnectivity()
    traces = {t.m_Uuid.AsString(): t for t in board.GetTracks()}
    remaining = set(traces)
    orphaned = []
    groups = []
    represented = Counter()
    while remaining:
        uid = min(remaining)
        item = traces[uid]
        copper, pads = set(), set()
        for contact in graph.GetConnectedItems(item):
            key = contact.m_Uuid.AsString()
            if key in traces:
                copper.add(key)
            elif isinstance(contact, k.PAD):
                pads.add(key)
            elif isinstance(contact, k.ZONE):
                represented[key] += 1
        if uid not in copper or not pads:
            orphaned.append([item.GetNetname(), uid])
        remaining.difference_update(copper | {uid})
        groups.append([item.GetNetname(), sorted(copper), sorted(pads)])
    layers = []
    for zone in board.Zones():
        if zone.GetIsRuleArea():
            continue
        uid = zone.m_Uuid.AsString()
        for layer in zone.GetLayerSet().Seq():
            poly = zone.GetFilledPolysList(layer)
            rings = sorted(
                [
                    contour(poly.COutline(i)),
                    sorted(contour(poly.CHole(i, h)) for h in range(poly.HoleCount(i))),
                ]
                for i in range(poly.OutlineCount())
            )
            layers.append(
                dict(
                    uid=uid,
                    net=zone.GetNetname(),
                    layer=board.GetLayerName(layer),
                    contours=len(rings),
                    islands=sum(zone.IsIsland(layer, i) for i in range(len(rings))),
                    hash=signature(rings),
                    removal=zone.GetIslandRemovalMode(),
                    connected=represented[uid],
                )
            )
    return dict(
        opens=graph.GetUnconnectedCount(False),
        orphaned=orphaned,
        track_via_count=len(traces),
        components=len(groups),
        connected_sha256=signature(sorted(groups)),
        polygons=sorted(layers, key=lambda z: (z["layer"], z["uid"])),
    )


def main(path):
    board = k.LoadBoard(str(path))
    initial = examine(board)
    filler = k.ZONE_FILLER(board)
    filler.Fill(board.Zones())
    final = examine(board)
    print(
        json.dumps(
            dict(
                board_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                saved=initial,
                refill=final,
                identical=initial == final,
            ),
            indent=2,
        )
    )
    if (
        initial != final
        or initial["orphaned"]
        or initial["opens"]
        or not initial["polygons"]
        or any(
            z["islands"]
            or not z["contours"]
            or z["contours"] != z["connected"]
            or z["removal"] != k.ISLAND_REMOVAL_MODE_ALWAYS
            for z in initial["polygons"]
        )
    ):
        raise SystemExit("Filled polygon or connected-copper review required")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
