"""Build a portable local gallery of the available Phase 7.6 review outputs.

Run python -m scripts.review_phase76 ~/Movies/CineForge-76 after each batch.
The only output is Review.html. Keep it beside the relative media directories.
"""

import argparse
import hashlib
import json
import subprocess
from fractions import Fraction
from html import escape
from pathlib import Path
from urllib.parse import quote

from PIL import Image

STUDIES = (
    (
        "A",
        "inspect",
        "Operator inspection",
        "Inspect body proportions, the hood and mask, glove seams and fabric. Check deformation in the movement studies below.",
    ),
    (
        "B",
        "stride",
        "Walk, stop and turn",
        "Watch both soles in the fixed view. Check the pause, transfer of weight and the first step out of the turn.",
    ),
    (
        "C",
        "lift",
        "Crouch, grasp and lift",
        "Check the fingers against the handles, the moment the case leaves the floor and the balance of the first loaded step.",
    ),
    (
        "D",
        "terrain",
        "Mountain forest",
        "Compare canopy repetition, rock scale, ridge silhouettes and ground detail at wide and close range.",
    ),
    (
        "E",
        "cave",
        "Flooded limestone",
        "Follow the transition from daylight to practical lighting. Inspect wet rock, the waterline, reflections and visibility.",
    ),
    (
        "F",
        "swim",
        "Underwater movement",
        "Watch the right hand along the guide, fin recovery, body trim and clearance through the flooded passage.",
    ),
    (
        "G",
        "sequence",
        "The connected sequence",
        "Follow screen direction, geography and continuity between cuts. This illustrative route uses an anonymous adult. Equipment changes off camera.",
    ),
)
PORTRAITS = (
    ("front", "Front"),
    ("side", "Profile"),
    ("rear", "Rear"),
    ("head", "Head and mask"),
    ("hand", "Glove and wrist"),
    ("fabric", "Garment detail"),
)
VIEWS = {
    "D": (("D-wide", "Mountain range"), ("D-close", "Forest floor")),
    "E": (("E-entry", "Entrance"), ("E-pool", "Flooded chamber")),
}
FILES = (
    ("scene.blend", "Blender scene"),
    ("project.json", "Project"),
    ("review.jpg", "Contact sheet"),
    ("review.json", "Frame review"),
    ("metrics.json", "Render metrics"),
    ("audit.json", "Motion audit"),
    ("balance.json", "Projected support"),
    ("runs.jsonl", "Render runs"),
    ("camera.json", "Camera data"),
    ("motion.jsonl", "Motion data"),
)


def available(base, name):
    try:
        file = (base / name).resolve(strict=True)
        return file.is_relative_to(base) and file.is_file() and file.stat().st_size > 0
    except (OSError, RuntimeError):
        return False


def json_data(base, name):
    if available(base, name):
        try:
            data = json.loads((base / name).read_bytes())
            if isinstance(data, dict):
                return data
        except (OSError, ValueError):
            pass
    return {}


def links(base, files):
    parts = []
    for name, label in files:
        if available(base, name):
            parts.append(
                f'<a target="_blank" rel="noopener" href="{quote(name)}">{escape(label)} ↗</a>'
            )
    return '<div class="files">' + "".join(parts) + "</div>" if parts else ""


def picture(base, title, variants):
    choices = []
    for name, mode in variants:
        if not available(base, name):
            continue
        try:
            with Image.open(base / name) as image:
                w, h = image.size
                image.verify()
        except (OSError, ValueError, SyntaxError):
            continue
        choices.append((quote(name), escape(mode), w, h))
    if not choices:
        return ""
    title = escape(title)
    path, mode, w, h = choices[0]
    switches = ""
    if len(choices) > 1:
        switches = (
            '<div class="variants">'
            + "".join(
                f'<a href="{url}" aria-current="{str(i == 0).lower()}">{label}</a>'
                for i, (url, label, _, _) in enumerate(choices)
            )
            + "</div>"
        )
    return f'''<figure>
      <a class="zoom" href="{path}"><img loading="lazy" src="{path}" alt="{title} · {mode}" width="{w}" height="{h}"></a>
      <figcaption><strong>{title}</strong><span>{mode}</span></figcaption>{switches}
    </figure>'''


def movie(base, name):
    """Probe a finished local MP4. A partial output must not appear as a finished clip."""
    if not available(base, name):
        return ""
    try:
        stream = json.loads(
            subprocess.check_output(
                [
                    "ffprobe",
                    "-v",
                    "error",
                    "-protocol_whitelist",
                    "file",
                    "-f",
                    "mov",
                    "-select_streams",
                    "v:0",
                    "-show_entries",
                    "stream=width,height,nb_frames,avg_frame_rate",
                    "-of",
                    "json",
                    str(base / name),
                ],
                stderr=subprocess.DEVNULL,
                timeout=15,
            )
        )["streams"][0]
        fps = float(Fraction(stream["avg_frame_rate"]))
        frames = int(stream["nb_frames"])
        w, h = int(stream["width"]), int(stream["height"])
        if min(fps, frames, w, h) <= 0:
            raise ValueError("Invalid movie stream")
    except (
        OSError,
        subprocess.SubprocessError,
        ValueError,
        LookupError,
        ZeroDivisionError,
    ) as error:
        print(f"Skipped unreadable clip {name} ({error})")
        return ""
    path = quote(name)
    info = f"{frames / fps:g} s · {frames} frames · {fps:g} fps · {w} × {h}"
    markers = {
        "stride/study.mp4": [(56, "Pause"), (71, "Turn")],
        "lift/study.mp4": [(41, "Grip"), (50, "Lift"), (89, "Loaded step")],
        "swim/study.mp4": [(72, "Line contact"), (119, "Wall clearance")],
        "sequence/study.mp4": [
            (48, "Approach"),
            (102, "Case"),
            (180, "Entrance"),
            (240, "Dive"),
        ],
    }
    cues = "".join(
        f'<button data-frame="{frame}">{label} · {frame}</button>'
        for frame, label in markers.get(name, [])
        if frame < frames
    )
    poster = {
        "sequence/study.mp4": "sequence/approach.jpg",
        "Tham-Luang-20s.mp4": "swim/guide.jpg",
    }.get(name)
    still = f' poster="{poster}"' if poster and available(base, poster) else ""
    player = f'''<div class="player">
      <video controls playsinline preload="metadata" data-fps="{fps}" width="{w}" height="{h}" src="{path}"{still}></video>
      <div class="tools">
        <button data-step="-1" aria-label="Previous frame">−1 frame</button>
        <button data-step="1" aria-label="Next frame">+1 frame</button>
        <button class="rate" aria-pressed="false">½ speed</button>
        <a target="_blank" rel="noopener" href="{path}">Open MP4 ↗</a>
      </div>
      <div class="tools">{cues}</div>
      <p class="numbers">{info} · <span class="frame">Frame 0</span></p>
    </div>'''
    if name.startswith("inspect/"):
        return (
            "<details><summary>Six inspection views · "
            + info
            + "</summary>"
            + player
            + "</details>"
        )
    return player


def evidence(base, folder):
    audit = json_data(base, folder + "/audit.json")
    scene = folder + "/scene.blend"
    if not audit or not available(base, scene):
        return ""
    with (base / scene).open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != audit.get(
            "blend_sha256"
        ):
            return '<p class="warning">The motion audit and saved scene could not be matched. Recheck before relying on these measurements.</p>'
    facts = []
    feet = audit.get("foot_contact", {})
    if feet:
        for side in ("L", "R"):
            value = feet.get(side, {}).get("max_support_xy_drift_m")
            if isinstance(value, (float, int)):
                facts.append(f"{side} · max planted drift {value * 1000:.3f} mm")
        overlaps = feet.get("tread_intersection_frames", [])
        if overlaps:
            facts.append(f"Intersecting soles on {len(overlaps)} frames")
    for side in ("L", "R"):
        hand = audit.get("contact", {}).get("hands", {}).get(side, {})
        nearest = hand.get("min_hand_vertex_to_surface_m", {}).get("min")
        if isinstance(nearest, (float, int)):
            facts.append(
                f"{side} · hand {'overlap' if nearest < 0 else 'closest gap'} {abs(nearest) * 1000:.2f} mm"
            )
    wall = audit.get("limestone", {}).get("min_signed_gap_m")
    if isinstance(wall, (float, int)):
        facts.append(f"Minimum sampled suit clearance {wall:.3f} m")
    return (
        '<p class="evidence">Saved scene samples<br>'
        + " &nbsp; / &nbsp; ".join(facts)
        + "</p>"
        if facts
        else ""
    )


def environment(base, letter):
    figures = []
    folders = set()
    for prefix, title in VIEWS[letter]:
        options = []
        if prefix == "D-wide" and available(base, "sequence/valley.jpg"):
            options.append(("sequence/valley.jpg", "7.6 · Film camera"))
        for mode in ("lit", "neutral"):
            for folder in ("vista", "revised", "after"):
                if folder == "vista" and prefix != "D-wide":
                    continue
                name = f"environment/{folder}/{prefix}-{mode}.png"
                if available(base, name):
                    label = "Lit" if mode == "lit" else "Neutral"
                    if (
                        prefix == "D-wide"
                        and mode == "neutral"
                        and folder != "vista"
                        and "vista" in folders
                    ):
                        label = "Earlier neutral"
                    options.append((name, "7.6 · " + label))
                    folders.add(folder)
                    break
        if options:
            options.append((f"environment/before/{prefix}-lit.png", "7.5 · Rejected"))
            figures.append(picture(base, title, options))
    if letter == "D" and available(base, "environment/fern/D-close-lit.png"):
        figures.append(
            picture(
                base,
                "Separate forest detail · Powered by Poly Haven",
                [
                    ("environment/fern/D-close-lit.png", "Lit · 47 mm"),
                    ("environment/fern/D-close-neutral.png", "Neutral · 47 mm"),
                ],
            )
        )
        folders.add("fern")
    if not any(figures):
        return ""
    files = (
        [("sequence/valley/scene.blend", "Film ridges · Blender")]
        if letter == "D"
        else []
    )
    for folder in sorted(folders):
        for file, label in (
            ("environment.blend", "Blender scene"),
            ("measurements.json", "Metrics"),
            ("environment-checks.json", "Checks"),
        ):
            files.append(
                (f"environment/{folder}/{file}", f"{folder.title()} · {label}")
            )
    files.extend(
        [
            ("environment/credits.json", "Material credits"),
            ("environment/before/measurements.json", "7.5 diagnostic metrics"),
        ]
    )
    return (
        '<div class="grid">'
        + "".join(figures)
        + '</div><p class="caption">The rejected 7.5 comparisons are diagnostic renders from the earlier scene at matching camera positions. Neutral lighting helps isolate surface detail.</p>'
        + links(base, files)
    )


def study(base, letter, folder):
    if letter in VIEWS:
        return environment(base, letter)
    media = ""
    if letter == "A":
        shots = "".join(
            picture(base, title, [(f"inspect/{file}.jpg", "7.6")])
            for file, title in PORTRAITS
        )
        if shots:
            media = '<div class="grid portraits">' + shots + "</div>"
        media += picture(
            base,
            "Crouched deformation and hand placement",
            [("deformation/grip.jpg", "7.6 · 1080p study")],
        )
    media += movie(base, folder + "/study.mp4")
    if not media:
        return ""
    files = [(folder + "/" + file, label) for file, label in FILES]
    if letter == "A":
        files.append(("assets/Field-operator.blend", "Fitted operator"))
        files.append(("deformation/scene.blend", "Contact pose · Blender"))
    if letter == "F":
        files.append(("swim/clearance.json", "Equipment and passage inspection"))

    if letter == "G":
        files.append(("Tham-Luang-30s.mp4", "30 seconds with original score"))
        for name in ("valley", "stride", "lift", "entry", "swim"):
            files.append((f"sequence/{name}/scene.blend", name.title() + " scene"))
    return media + evidence(base, folder) + links(base, files)


def generate(base):
    base = base.resolve(strict=True)
    content = []
    nav = []

    def section(index, title, text, body):
        if not body:
            return
        mark = "Rejected · 7.5" if index == "7.5" else "Unapproved · 7.6"
        nav.append(f'<a href="#part-{index}" title="{title}">{index}</a>')
        content.append(f"""<section id="part-{index}">
          <header><span class="index">{index}</span><div><h2>{title}</h2><p>{text}</p></div>
          <span class="status">{mark}</span></header>{body}</section>""")

    for letter, folder, title, note in STUDIES:
        section(letter, title, note, study(base, letter, folder))
    count = len(content)
    short = movie(base, "Tham-Luang-20s.mp4")
    if short:
        section(
            "20s",
            "Tham Luang · Short edit",
            "Twenty seconds from the same CineForge render cache, with the earlier project's synthesized score. Illustrative geography and an anonymous adult.",
            short
            + links(
                base,
                [
                    ("short-edit.json", "Frame ranges and score checksum"),
                    ("audit/short.jpg", "Six frames from the edit"),
                ],
            ),
        )
    transfer = movie(base, "rigs/CMU-07_01-study.mp4")
    if transfer:
        section(
            "CMU",
            "Motion transfer test",
            "Supplemental study using CMU 07_01 with different wardrobe. Inspect the known boot and pack problems separately from the authored movement in B.",
            transfer
            + links(
                base,
                [
                    ("rigs/metrics/metrics.json", "Revised suit · measurement only"),
                    ("reports/PHASE76_RIGS.md", "Original and revised motion tests"),
                    ("rigs/verification.json", "Clip metrics"),
                    ("rigs/review.jpg", "Motion sheet"),
                    ("rigs/scene.blend", "Blender scene"),
                ],
            ),
        )
    before = picture(
        base, "Diver silhouette", [("before/old-diver.jpg", "7.5 · Rejected")]
    ) + picture(
        base, "Sequence contact sheet", [("before/frames.jpg", "7.5 · Rejected")]
    )
    if before:
        before += picture(
            base, "Fitted diver", [("swim/guide.jpg", "7.6 · Fitted study")]
        )
        before += picture(
            base, "New approach", [("sequence/approach.jpg", "7.6 · Approach")]
        )
        section(
            "7.5",
            "Rejected baseline",
            "The earlier review flagged the segmented figure, robotic movement and blocky terrain. Use these stills for context when comparing the new work.",
            '<div class="grid baseline">'
            + before
            + "</div>"
            + links(base, [("audit/before.json", "Earlier scene measurements")]),
        )
    resources = links(
        base,
        [
            ("licenses.json", "Asset licences"),
            ("licences.json", "Asset licences"),
            ("manifest.json", "Review manifest"),
            ("reports/PHASE76.md", "Root causes"),
            ("reports/PHASE76_TESTS.md", "Test report"),
            ("credits.json", "Credits"),
        ],
    )
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <title>7.6 · Visual review · CineForge Studio</title><style>{STYLE}</style></head><body>
    <div class="wrap"><nav aria-label="Studies"><a class="brand" href="#top">CineForge <span>Studio</span></a>{"".join(nav)}</nav>
    <main id="top"><div class="intro"><p class="kicker">Phase 7.6 &nbsp; / &nbsp; Local screening &nbsp; / &nbsp; Unapproved</p>
    <h1>Visual review</h1><p>Inspect the original frames and continuous clips. Look for believable movement, material detail and contact. The cave route is illustrative. Historical accuracy and visual quality remain unverified.</p>
    <p class="count">{count} of 7 studies available · Open any still to inspect it at full size.</p></div>
    {"".join(content)}</main>
    <footer>{resources}CineForge Studio &nbsp; / &nbsp; Phase 7.6 &nbsp; / &nbsp; Human review pending</footer></div>
    <dialog aria-label="Frame inspection"><form method="dialog"><button>Close ×</button><a target="_blank" rel="noopener">Original file ↗</a></form><img alt=""><p></p></dialog>
    <script>{SCRIPT}</script></body></html>"""
    dest = base / "Review.html"
    if dest.is_symlink():
        raise ValueError("Use a regular Review.html output file.")
    dest.write_text(page, encoding="utf-8")
    print(f"Wrote {dest} with {count} of seven studies.")
    return dest


STYLE = """
:root{color-scheme:dark;--bg:#101416;--paper:#f3f0e7;--dim:#b2bcbe;--rule:#333c40;--signal:#edbd78}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--paper);font:16px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}
.wrap{width:min(1180px,92vw);margin:auto}a{color:inherit;text-decoration:none}
nav{display:flex;align-items:center;gap:5px;position:sticky;top:0;z-index:2;background:var(--bg);padding:15px 0;border-bottom:1px solid var(--rule)}
nav a,.kicker,.index,.status,.count,.numbers,.files,.variants,footer{font:12px/1.5 ui-monospace,Menlo,monospace}
nav a{padding:7px 11px;color:var(--dim);text-align:center;border-radius:5px}
nav .brand{margin-right:auto;padding-left:0;color:var(--paper);font:600 17px/1.4 -apple-system,BlinkMacSystemFont,sans-serif;letter-spacing:-.6px}
.brand span{color:var(--dim);font-weight:400}
nav a:hover,.files a:hover,.tools a:hover,.variants a:hover{color:var(--signal)}
.intro{padding:clamp(36px,5vw,70px) 0 36px}
p{margin:0;max-width:76ch;color:var(--dim)}h1,h2{margin:0;color:var(--paper);font-family:Georgia,serif;font-weight:400;line-height:1.12}
h1{font-size:clamp(46px,7vw,88px);letter-spacing:-.045em;margin:9px 0 16px}
h2{font-size:clamp(28px,3vw,39px);letter-spacing:-.025em;margin-bottom:8px}
.kicker,.status,.index{color:var(--signal);text-transform:uppercase;letter-spacing:.095em}
.count{margin-top:18px;color:var(--paper)}section{scroll-margin-top:80px;padding:34px 0 50px;border-top:1px solid var(--rule)}
header{display:flex;align-items:flex-start;gap:20px;margin:0 0 24px}
header p{font-size:15px;margin-right:20px}.index{font-size:19px;margin-top:5px;min-width:28px}
.status{margin:8px 0 0 auto;white-space:nowrap;font-size:11px}
[id="part-7.5"] :is(.status,.index),.warning{color:#f3998d}
.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:22px 16px}.portraits{grid-template-columns:repeat(3,minmax(0,1fr))}
figure{margin:0;min-width:0}.zoom{display:block;cursor:zoom-in;background:#080a0b;overflow:hidden;border-radius:5px}
img,video{display:block;max-width:100%;height:auto}.zoom img{width:100%}
figcaption,.tools,dialog form{display:flex;gap:10px;align-items:center;justify-content:space-between}
figcaption{font-size:14px;padding:10px 0 4px;color:var(--dim)}
figcaption strong{font-weight:500;color:var(--paper)}
.files,.variants{display:flex;gap:8px 16px;flex-wrap:wrap;margin-top:14px;align-items:center}
.files a{border-bottom:1px solid #667076;padding:4px 0}.variants{gap:6px}
.variants a,button{display:inline-block;background:#1b2226;border:1px solid var(--rule);color:var(--paper);padding:7px 10px;border-radius:5px;cursor:pointer;font-size:13px}
.variants a[aria-current=true],button[aria-pressed=true]{background:#f1e8d9;border-color:#f1e8d9;color:#171412}
.variants a:last-child[href*="/before/"][aria-current=true]{background:#fab6a6}
button:hover{border-color:var(--signal)}:focus-visible{outline:2px solid var(--signal);outline-offset:3px}
details{margin-top:20px}summary{font-size:14px;color:var(--dim);cursor:pointer;width:fit-content}
.player{padding-top:4px}.player video{margin:auto;max-height:72vh;width:100%;object-fit:contain;background:#060708;border-radius:6px}
.tools{justify-content:flex-start;flex-wrap:wrap;padding:12px 0;font-size:14px}.tools a{margin-left:auto}.numbers{color:var(--dim)}
.caption,.evidence{margin-top:18px;font-size:14px}
.evidence{border-left:2px solid #5b7b78;padding-left:15px;max-width:none;font-variant-numeric:tabular-nums}
footer{padding:24px 0 52px;border-top:1px solid var(--rule);color:var(--dim)}footer .files{margin:0 0 20px}
dialog{border:0;background:#0c0e10;padding:16px;width:fit-content;color:var(--paper);max-width:96vw;border-radius:8px}
dialog::backdrop{background:#05090bec}dialog img{max-width:90vw;max-height:78vh;object-fit:contain}
dialog form{font-size:14px;margin-bottom:14px}dialog p{margin-top:8px}
@media(max-width:840px){.portraits{grid-template-columns:repeat(2,minmax(0,1fr))}.status{font-size:10px}nav{gap:1px}}
@media(max-width:690px){
 nav{flex-wrap:wrap;padding:8px 0}nav a{padding:6px clamp(5px,2vw,10px)}
 nav .brand{flex-basis:100%;text-align:left;font-size:15px}section{scroll-margin-top:103px;padding:26px 0 34px}
 .grid{grid-template-columns:1fr}.intro{padding:32px 0}header{display:grid;grid-template-columns:auto 1fr;gap:10px}
 .index{min-width:0;margin-top:0}.status{grid-row:1;grid-column:2;margin:5px 0}header div{grid-column:span 2}
 header p{margin:0}.tools{gap:6px}.tools a{margin-left:0}.tools button{padding:7px}.kicker,.count{font-size:11px}
}
"""

SCRIPT = """
const dialog=document.querySelector('dialog');
document.querySelectorAll('figure').forEach(figure=>{
  const zoom=figure.querySelector('.zoom'), title=figure.querySelector('strong').textContent;
  const img=zoom.querySelector('img'), switches=figure.querySelectorAll('.variants a');
  switches.forEach(option=>option.addEventListener('click',event=>{
    if(event.metaKey||event.ctrlKey||event.shiftKey)return;
    event.preventDefault();
    switches.forEach(other=>other.setAttribute('aria-current',String(option===other)));
    img.src=zoom.href=option.getAttribute('href');
    img.alt=title+' · '+option.textContent;
    figure.querySelector('figcaption span').textContent=option.textContent;
  }));
  zoom.addEventListener('click',event=>{
    if(!dialog.showModal||event.metaKey||event.ctrlKey||event.shiftKey)return;
    event.preventDefault();
    const view=dialog.querySelector('img');
    view.src=dialog.querySelector('a').href=zoom.getAttribute('href');
    view.alt=dialog.querySelector('p').textContent=img.alt;
    dialog.showModal();
  });
});
dialog.addEventListener('click',event=>{if(event.target===dialog)dialog.close()});
const videos=document.querySelectorAll('video');
videos.forEach(video=>{
  video.addEventListener('play',()=>videos.forEach(other=>{if(other!==video)other.pause()}));
  const actions=video.closest('.player'), fps=Number(video.dataset.fps);
  const counter=actions.querySelector('.frame');
  const current=()=>Math.min(Math.round(video.duration*fps)-1,Math.floor(video.currentTime*fps+.0001));
  const update=()=>{if(Number.isFinite(video.duration))counter.textContent='Frame '+current()};
  ['timeupdate','seeked','pause'].forEach(event=>video.addEventListener(event,update));
  actions.querySelectorAll('[data-step],[data-frame]').forEach(button=>button.addEventListener('click',()=>{
    if(!Number.isFinite(video.duration))return;
    video.pause();
    const frame=button.dataset.frame===undefined?current()+Number(button.dataset.step):Number(button.dataset.frame);
    video.currentTime=Math.max(0,Math.min((frame+0.01)/fps,video.duration-0.99/fps));
  }));
  const rate=actions.querySelector('.rate');
  rate.addEventListener('click',()=>{video.playbackRate=video.playbackRate===.5?1:.5});
  video.addEventListener('ratechange',()=>rate.setAttribute('aria-pressed',String(video.playbackRate===.5)));
});
"""


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    generate(parser.parse_args().directory)
