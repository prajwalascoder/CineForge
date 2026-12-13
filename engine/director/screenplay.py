"""Normalize screenplay formatting before lowering to the existing Board."""

import re
from dataclasses import dataclass
from typing import get_args

from engine.core.models import Settings, Style
from engine.director.capabilities import registry

TIME = r"(?:\d+:)?\d+(?:\.\d+)?"
SPAN = re.compile(
    rf"^\[?({TIME})\s*(?:s(?:ec(?:onds?)?)?)?\s*(?:-|to)\s*({TIME})\s*(?:seconds?|secs?|s)?\]?(?=\s|[:.)-]|$)",
    re.IGNORECASE,
)
MARK = re.compile(r"^(?:scene\s*#?(\d+)\b|(\d+)[.)](?=\s))\s*[:.)-]*\s*", re.IGNORECASE)
DURATION = re.compile(
    r"\b(\d+(?:\.\d+)?)\s*-?\s*(seconds?|secs?|s|minutes?|mins?)\b", re.IGNORECASE
)
FORMAT = re.compile(
    r"\b(?:resolution|frame rate|fps|aspect ratio|visual style|style|output(?: requirements)?|format|settings|total duration|duration)\s*:",
    re.IGNORECASE,
)
SUBJECT = re.compile(
    r"\b(?:"
    + "|".join(re.escape(n) for p in registry.providers.values() for n in p.subjects)
    + r")s?\b",
    re.IGNORECASE,
)


def duration_of(text):
    m = DURATION.search(text)
    return float(m[1]) * (60 if m[2].lower().startswith("m") else 1) if m else None


def seconds(value):
    if ":" not in value:
        return float(value)
    minutes, rest = value.split(":")
    if float(rest) >= 60:
        raise ValueError("Use minutes and seconds, for example 01:05.")
    return int(minutes) * 60 + float(rest)


def output(brief):
    """Collect export options separately from the scene text."""
    text = brief.prompt.casefold().replace("**", "").replace("×", "x")
    values = {}

    def assign(key, value):
        if key in values and values[key] != value:
            raise ValueError(
                f"Conflicting {key} instructions. Choose one output format."
            )
        values[key] = value

    sizes = {
        Settings(profile=p).size: p
        for p in get_args(Settings.model_fields["profile"].annotation)
    }
    for w, h in re.findall(r"\b(\d{3,5})\s*x\s*(\d{3,5})\b", text):
        dims = sorted([int(w), int(h)], reverse=True)
        if tuple(dims) not in sizes:
            raise ValueError(
                f"Unsupported resolution {w} × {h}. Choose a Studio preset."
            )
        assign("profile", sizes[tuple(dims)])
        assign("vertical", int(w) < int(h))
    for p in re.findall(r"\b(\d{3,4}p|\d+k)\b", text):
        if p not in ("720p", "1080p", "1440p", "4k"):
            raise ValueError("Unsupported resolution " + p)
        assign("profile", "4K" if p == "4k" else p)
    for match in re.finditer(
        r"(\d+(?:\.\d+)?)\s*fps\b|(?:frame rate|fps)\s*:?\s*(\d+(?:\.\d+)?)", text
    ):
        fps = float(match[1] or match[2])
        if fps not in (12, 24, 30):
            raise ValueError("Supported frame rates are 12, 24 and 30 fps.")
        assign("fps", int(fps))
    if re.search(r"\b(?:frame rate|fps)\s*:", text) and "fps" not in values:
        raise ValueError("Enter a numeric frame rate of 12, 24 or 30 fps.")
    if re.search(r"\bresolution\s*:", text) and "profile" not in values:
        raise ValueError("Enter a supported resolution, for example 1920 × 1080.")
    for a, b in re.findall(
        r"(?<!\d)(\d{1,2})\s*:\s*(\d{1,2})\b",
        re.sub(r"\d+:\d+\s*[-–—]\s*\d+:\d+", "", text),
    ):
        if (a, b) in (("9", "16"), ("16", "9")):
            assign("vertical", a == "9")
    if re.search(r"aspect ratio\s*:?\s*(?!(?:16\s*:\s*9|9\s*:\s*16)\b)\d", text):
        raise ValueError("Choose 16:9 or 9:16.")
    if re.search(r"\b(?:portrait|vertical)\b", text):
        assign("vertical", True)
    if re.search(r"\b(?:landscape|horizontal)\b", text):
        assign("vertical", False)
    brief.settings = Settings.model_validate(
        {
            **brief.settings.model_dump(),
            **{k: v for k, v in values.items() if k not in brief.overrides},
        }
    )
    if re.search(
        r"\b(?:duration|length)\s*:\s*-|(?<![\w\d])(-\d+)\s*-?seconds?\b", text
    ) and not re.search(r"\d\s*-\d+\s*seconds?", text):
        raise ValueError("Duration must be positive.")
    for style in get_args(Style):
        if re.search(rf"\b{style.lower()}\b", text) and "style" not in brief.overrides:
            brief.style = style
    if re.search(
        r"\b(?:narration|voiceover|slideshow|music)\b",
        re.sub(
            r"\b(?:no|without)\s+(?:a\s+)?(?:narration|voiceover|slideshow|music)\b",
            "",
            text,
        ),
    ):
        raise ValueError(
            "This director produces silent animated video. Use the editor for audio or archival media."
        )
    if re.search(r"\b(?:avi|mov|webm|mkv|prores|gif)\b", text):
        raise ValueError("This workflow exports H.264 MP4.")


@dataclass
class Cue:
    chapter: str
    text: str
    start: float | None = None
    end: float | None = None
    duration: float | None = None


def layout(brief):
    text = (
        brief.prompt.translate(str.maketrans("–—−", "---"))
        .replace("**", "")
        .replace(chr(96), "")
    )
    text = re.sub(r"(?i)[ \t]+(?=scene\s*#?\d+\s*[:.)-])", "\n", text)
    text = re.sub(r"(?<!\d\.)(?<=[.!;])\s+|\s*;\s*", "\n", text)
    chapter = ""
    cues = []
    preamble = []
    directions = []
    plain = []
    for line in text.splitlines():
        heading = line.lstrip().startswith("#")
        line = line.strip(' \t#*-•"“”')
        if not line:
            continue
        mark = MARK.match(line)
        if mark:
            number = int(mark[1] or mark[2])
            if number != len(cues) + 1:
                raise ValueError(f"Expected scene {len(cues) + 1}, found {number}.")
            line = line[mark.end() :]
        stamp = SPAN.match(line.lstrip("("))
        if stamp and not mark and cues and not cues[-1].text and cues[-1].start is None:
            cues.pop()
        if mark or stamp:
            if stamp:
                line = line.lstrip("(")[stamp.end() :].lstrip(" :.)-")
            cues.append(
                Cue(
                    chapter,
                    line,
                    seconds(stamp[1]) if stamp else None,
                    seconds(stamp[2]) if stamp else None,
                )
            )
            continue
        if FORMAT.match(line) or re.fullmatch(
            r"(?i)(?:no |without ).+|(?:\d+\s*fps|\d+p|\d+k|\d+\s*[x×]\s*\d+|16:9|9:16|mp4)[. ]*",
            line,
        ):
            directions.append(line)
        elif heading:
            chapter = line
        elif re.match(
            r"(?i)^(use |with realistic|render |style |lighting:|camera:|effects:|visual effects:)",
            line,
        ) and not SUBJECT.search(line):
            directions.append(line)
        elif cues:
            cues[-1].text += " " + line
        else:
            plain.append((chapter, line))
    meta = " ".join(directions)
    if cues:
        preamble = [t for _, t in plain]
    else:
        # Wrapped descriptions stay with their shot.
        for ch, line in plain:
            # Separate a surface journey from its subsequent underwater descent.
            if re.search(r"(?i)\b(ship|vessel)\b", line):
                line = re.sub(
                    r"(?i),\s*(?:and )?(?=(?:a |the )?(?:descending |yellow )*(?:research )?(?:submarine|submersible)\b)",
                    ", then ",
                    line,
                )
            parts = re.split(
                r"(?i)(?:^|,?\s+)(?:and then|then|next|followed by|finally|cut to)\b[:,]?\s*"
                r"|,\s+(?:and )?(?=(?:a |an |the )?(?:final |yellow )?(?:research )?(?:submarine|vessel|aircraft|planet|motor|wide (?:underwater )?shot)\b)",
                line,
            )
            for i, part in enumerate(parts):
                if not part.strip():
                    continue
                if (
                    not cues
                    and not SUBJECT.search(part)
                    and (
                        duration_of(part)
                        or re.search(
                            r"\b(?:documentary|video|film|animation)\b",
                            part,
                            re.IGNORECASE,
                        )
                    )
                ):
                    preamble.append(part)
                    continue
                if (
                    cues
                    and ch == cues[-1].chapter
                    and not i
                    and (
                        not SUBJECT.search(part)
                        or re.match(
                            r"(?i)^(?:with |and |while |using |around |above |over |across )",
                            part,
                        )
                    )
                ):
                    cues[-1].text += " " + part
                else:
                    cues.append(Cue(ch, part))
    if not cues:
        raise ValueError("Enter a scene with a subject and action.")
    intro = " ".join(preamble)
    declared = re.search(
        r"\b(?:duration|length)\s*:\s*(\d+(?:\.\d+)?)\b", meta, re.IGNORECASE
    )
    specified = duration_of(intro)
    if specified is None:
        specified = duration_of(meta)
    if declared and specified is None:
        specified = float(declared[1])
    if specified is not None and not 0.25 <= specified <= 1800:
        raise ValueError("Choose a duration between 0.25 and 1800 seconds.")
    if not specified and len(cues) > 1:
        m = re.search(
            r"(?i)(\d+(?:\.\d+)?\s*-?\s*(?:seconds?|minutes?))\s+(?:[\w-]+ ){0,4}(?:video|sequence|documentary|film|animation)\b",
            cues[0].text,
        )
        if m:
            specified = duration_of(m[1])
            cues[0].text = cues[0].text.replace(m[1], "")
    if brief.duration and specified and abs(brief.duration - specified) > 1e-6:
        raise ValueError(
            "Duration differs from the prompt. Clear the duration field or match the prompt."
        )
    total = brief.duration or specified
    count = re.search(
        r"(?i)\b(\d+|one|two|three|four|five|six)\s+scenes\b",
        intro + " " + meta + " " + cues[0].text,
    )
    if count:
        n = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6}.get(
            count[1].lower(), count[1]
        )
        if int(n) != len(cues):
            raise ValueError(
                f"Requested {n} scenes but found {len(cues)}. Use numbered scene headings."
            )
    cursor = 0
    timed = any(c.start is not None for c in cues)
    for i, cue in enumerate(cues, 1):
        cue.text = cue.text.strip(" .:-")
        if not cue.text:
            raise ValueError(f"Scene {i} needs a description.")
        if timed:
            if (
                cue.start is None
                or abs(cue.start - cursor) > 1e-6
                or cue.end <= cue.start
            ):
                raise ValueError(
                    f"Scene {i} must start at {cursor:g}s and end later. Check for gaps, overlaps or missing timestamps."
                )
            cue.duration = cue.end - cue.start
            cursor = cue.end
        else:
            cue.duration = duration_of(cue.text)
    known = sum(c.duration or 0 for c in cues)
    missing = sum(c.duration is None for c in cues)
    if total and not missing and abs(known - total) > 1e-6:
        raise ValueError(
            f"Timeline totals {known:g}s but the requested duration is {total:g}s."
        )
    pool = round((total - known) * brief.settings.fps) if total else 0
    left = missing
    for c in cues:
        if c.duration is None:
            if total:
                # Distribute indivisible frames without losing time at scene boundaries.
                n = round(pool / left)
                c.duration = n / brief.settings.fps
                left -= 1
                pool -= n
            else:
                c.duration = 6
        if c.duration < 0.25:
            raise ValueError(
                "Each scene needs at least 0.25 seconds. Check the total duration."
            )
    if sum(c.duration for c in cues) > 1800:
        raise ValueError("Split the timeline into sections of at most 1800 seconds.")
    return cues, intro, meta
