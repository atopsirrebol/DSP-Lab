from pathlib import Path
import json

s = json.loads(Path("voice.json").read_text())["rows"]
d = json.loads(Path("mix.json").read_text())
a = [
    '<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="360" viewBox="0 0 1100 360"><rect width="1100" height="360" rx="22" fill="#081e2a"/><g font-family="system-ui,sans-serif">'
]


def text(x, y, t, size=18, color="#c9dbe6"):
    a.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}">{t}</text>')


text(
    40, 44, "15   /   NEURAL AEC      •      LINEAR ARRAY    ─    4 MIC", 18, "#72ebc3"
)
text(40, 96, "被舍入的声音", 38, "white")
text(40, 141, "中文实录 · PCM16 零采样率（原增益）", 21)
text(568, 141, "弱双讲合成对照 · 信号误差比", 21)
for j, (k, t, col) in enumerate(
    [
        ("old", "旧版", "#ffbc78"),
        ("safe", "新版", "#72ebc3"),
        ("aec3", "AEC3", "#a6acff"),
    ]
):
    y = 190 + j * 54
    for x, v, unit, scale in [
        (40, s[k]["far"]["zero"], "%", 3.1),
        (568, d[k]["weak"][0], " dB", 18),
    ]:
        text(x, y, t)
        a.append(
            f'<rect x="{x+72}" y="{y-14}" width="{v*scale}" height="15" rx="6" fill="{col}"/>'
        )
        text(x + 392, y, f"{v:.2f}{unit}", 18, col)
a.append("</g></svg>")
Path("cover.svg").write_text("".join(a), encoding="utf8")
