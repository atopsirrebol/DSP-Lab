from pathlib import Path
import json

data = {
    k: json.loads(Path(k + ".json").read_text())["rows"] for k in ["speech", "quiet"]
}
svg = [
    '<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="376" viewBox="0 0 1100 376"><rect width="1100" height="376" rx="24" fill="#0a1c29"/><g font-family="system-ui,sans-serif" fill="#e7f2fc">'
]


def label(x, y, t, size=17, color="#b8ccdc"):
    svg.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}">{t}</text>')


label(36, 43, "14   /   FULL DUPLEX     •     RK3588   ×   XVF3800", 18, "#62e5c2")
label(36, 90, "助手说话时，麦克风听到了什么？", 34, "white")
for j, (case, name) in enumerate([("speech", "中文语音"), ("quiet", "低电平噪声")]):
    left = 37 + 536 * j
    label(left, 132, name + "     /     0 – 32 s     ·     dBFS")
    for v in [40, 80, 120]:
        y = 145 + (v - 20) * 1.42
        label(left, y + 5, "−" + str(v), 13)
        svg.append(f'<path d="M{left+38} {y}h438" stroke="#2b4659"/>')
    for i, (k, col, n) in enumerate(
        [
            ("neural", "#62e5c2", "Neural"),
            ("aec3", "#b39fff", "AEC3"),
            ("xmos", "#ffc472", "XMOS"),
        ]
    ):
        a = data[case][k]["levels"]
        pts = " ".join(
            f"{left+38+t*.274:.1f},{145+(-max(-140,min(-20,max(a[t:t+6])))-20)*1.42:.1f}"
            for t in range(0, len(a), 6)
        )
        svg.append(
            f'<polyline points="{pts}" stroke="{col}" stroke-width="1.8" fill="none"/>'
        )
        label(left + 42 + i * 142, 351, "● " + n, 16, col)
Path("cover.svg").write_text("".join(svg) + "</g></svg>", encoding="utf8")
