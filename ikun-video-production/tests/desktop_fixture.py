"""Synthetic Desktop 0.12.31 response shapes. Never read a local Desktop project."""
import json
from uuid import uuid4

from common import write


def response(data):
    return {"content": [{"type": "text", "text": data if isinstance(data, str) else json.dumps(data)}]}


def short(identifier):
    return identifier.replace("-", "")[:10]


def request(path, tool, args):
    write(path.with_suffix(".request.json"), dict(tool=tool, args=args))


def created(path, target):
    write(path, response(dict(**target, compositionWidth=1080, compositionHeight=1920,
                              surface="chatcut-desktop", status="project-created")))


def push(root, prep, aid):
    path = root/prep["save_response"]
    request(path, "push_asset", prep["push_asset"])
    body = dict(failed=0, succeeded=1, results=[dict(success=True, assetId=aid,
                sourcePath=prep["push_asset"]["filePath"])])
    write(path, dict(**response(body), structuredContent=body))


def captions(path, target, texts):
    request(path, "read_captions", target)
    write(path, response(dict(timelineId=target["timelineId"], cards=[
        dict(text=t, hidden=False, trackId="test") for t in texts],
        page=dict(offset=0, returned=len(texts), total=len(texts), hasMore=False),
        captions=dict(visible=True, tracks=[dict(id="test", visible=True)]))))


def capture(path, target, tracks=(), frames=60, more=False):
    """Generate independent preview text and inspect_item blocks for offline checks."""
    tid = target["timelineId"]
    request(path, "preview_timeline", dict(**target, views=["timeline"]))
    active = dict(id=tid, frameRate=30, compositionWidth=1080, compositionHeight=1920,
                  durationFrames=frames, trackCount=len(tracks))
    write(path.with_suffix(".project.json"), response(dict(
        project={"projectId": target["projectId"]}, activeTimeline=active)))
    lines, details, ids = [], [], []
    for i, track in enumerate(tracks):
        kind, track_id = track["type"], short(track["id"])
        lines.append(f'{kind[0].upper()}{i+1} {track_id} {kind} order={track["order"]}')
        for row in track["items"]:
            iid, aid = short(row["id"]), short(row["assetId"])
            start, duration = row["startFrame"], row["durationFrames"]
            lines.append(f'  [{start},{start+duration}) {kind} {iid} placed "sample" asset {aid} src [0,2)')
            item = dict(id=iid, assetId=aid, startFrame=start, durationFrames=duration,
                        enabled=True, type=kind)
            details.append(json.dumps(dict(item=item, track=dict(id=short(row["trackId"])),
                timeline=dict(id=short(row.get("timelineId", tid)), frameRate=30), asset=dict(id=aid))))
            ids.append(row["id"])
    lines.insert(0, f'Tracks {len(tracks)} | showing {len(ids)} of {len(ids)+int(more)} entries;')
    lines.insert(0, f'Timeline "Timeline" {tid} | 1080x1920 30fps | {frames}f (0s) | range [0,{frames})')
    write(path, response("\n".join(lines)))
    if rows := len(ids):
        for ix in range(0, rows, 10):
            sub = path.with_suffix((".items" if ix == 0 else f".items-{ix//10+1}") + ".json")
            request(sub, "inspect_item", dict(**target, itemIds=ids[ix:ix+10]))
            write(sub, response("\n---\n".join(details[ix:ix+10])))


def new_target():
    return dict(projectId=str(uuid4()), timelineId=str(uuid4()))
