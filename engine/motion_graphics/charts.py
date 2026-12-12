from PIL import Image, ImageDraw, ImageFont, ImageOps

from engine.core.config import ROOT


def frame(scene, size, u):
    w, h = size
    m = min(size)
    im = ImageOps.colorize(
        Image.linear_gradient("L").resize(size), "#193346", "#0a1018"
    )
    draw = ImageDraw.Draw(im)

    def font(scale):
        return ImageFont.truetype(ROOT / "assets/DejaVuSans-Bold.ttf", round(m * scale))

    text = font(0.035)
    accent = "#5ce4be"
    draw.text((w * 0.1, h * 0.15), scene.title[:34], font=font(0.05), fill="white")
    data = scene.values
    progress = 1 - max(0, 1 - u * 1.45) ** 3
    if scene.chart == "Counter":
        draw.text(
            (w * 0.5, h * 0.52),
            f"{data[-1] * progress:,.1f}",
            font=font(0.12),
            anchor="mm",
            fill=accent,
        )
        return im
    vals = [x / max(1, max(data)) for x in data]
    step = w * 0.8 / len(data)
    baseline = h * 0.78
    draw.line((w * 0.1, baseline, w * 0.9, baseline), "#7592a4", max(1, m // 300))
    points = []
    for j, v in enumerate(vals):
        x = w * 0.1 + step * (j + 0.5)
        y = baseline - v * progress * h * 0.42
        if scene.chart == "Bars":
            draw.rectangle((x - step * 0.28, y, x + step * 0.28, baseline), accent)
        else:
            points.append((x, y))
        draw.text(
            (x, y - m * 0.02), f"{data[j]:g}", font=text, fill="white", anchor="mb"
        )
        label = scene.labels[j] if j < len(scene.labels) else str(j + 1)
        draw.text(
            (x, baseline + m * 0.035), label, font=text, fill="#b6c5d4", anchor="mt"
        )
    if points:
        draw.line(points, accent, max(2, m // 125))
        for x, y in points:
            draw.ellipse(
                (x - m * 0.013, y - m * 0.013, x + m * 0.013, y + m * 0.013),
                fill="white",
            )
    return im
