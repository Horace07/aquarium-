"""Builds docs/assets/banner.svg (README title) from real catalog pieces: python tools/banner.py"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
CAT = ROOT / "aquarium" / "web" / "catalog"
W, H = 1280, 372


def iso(gx, gy, z=0, ox=822, oy=118):
    return ox + (gx - gy) * 32, oy + (gx + gy) * 16 - z


def piece(name, gx, gy, scale=1.0, tint=None):
    body = re.sub(r"^<svg[^>]*>|</svg>\s*$", "", (CAT / f"{name}.svg").read_text(encoding="utf-8").strip())
    if tint:  # same shading rule as the page for data-tint faces
        def shade(m):
            f = float(m.group(1)); n = int(tint[1:], 16)
            c = [round(v + (255 - v) * f if f > 0 else v * (1 + f)) for v in (n >> 16, (n >> 8) & 255, n & 255)]
            return f'fill="#{"".join(f"{v:02x}" for v in c)}" data-tint="{m.group(1)}"'
        body = re.sub(r'fill="#[0-9a-f]{6}" data-tint="([-0-9.]+)"', shade, body)
    x, y = iso(gx, gy)
    return f'<g transform="translate({x} {y}) scale({scale})">{body}</g>'


def floor(gx0, gy0, gx1, gy1):
    pts = " ".join(f"{x},{y}" for x, y in (iso(gx0, gy0), iso(gx1, gy0), iso(gx1, gy1), iso(gx0, gy1)))
    lines = "".join(f'<line x1="{iso(g, gy0)[0]}" y1="{iso(g, gy0)[1]}" x2="{iso(g, gy1)[0]}" y2="{iso(g, gy1)[1]}"/>' for g in range(gx0 + 1, gx1))
    lines += "".join(f'<line x1="{iso(gx0, g)[0]}" y1="{iso(gx0, g)[1]}" x2="{iso(gx1, g)[0]}" y2="{iso(gx1, g)[1]}"/>' for g in range(gy0 + 1, gy1))
    return f'<polygon points="{pts}" fill="#3d3328"/><g stroke="#352c22" stroke-width="1">{lines}</g>'


def robot(gx, gy, body="#d85a30", head="#e8714a", scale=1.0):
    x, y = iso(gx, gy)
    return (f'<g transform="translate({x} {y}) scale({scale})"><ellipse rx="14" ry="5" fill="#000" opacity=".25"/>'
            f'<rect x="-8" y="-9" width="6" height="9" rx="3" fill="#a64a28"/><rect x="2" y="-9" width="6" height="9" rx="3" fill="#a64a28"/>'
            f'<rect x="-12" y="-31" width="24" height="23" rx="7" fill="{body}"/><circle cy="-19.5" r="5.5" fill="#f3ead8"/><circle cy="-19.5" r="2.2" fill="#ef9f27"/>'
            f'<rect x="-14" y="-56" width="28" height="25" rx="8" fill="{head}"/><rect x="-10" y="-51" width="20" height="13" rx="4" fill="#2a2520"/>'
            f'<circle cx="-4.5" cy="-44.5" r="2.4" fill="#5dcaa5"/><circle cx="4.5" cy="-44.5" r="2.4" fill="#5dcaa5"/>'
            f'<line x1="0" y1="-56" x2="0" y2="-64" stroke="{head}" stroke-width="2.5"/><circle cy="-66" r="3.2" fill="#ef9f27"/></g>')


def main():
    # back row, then the aisle with the agent and two helpers, then the front row (painter's order)
    scene = [floor(0, 0, 9, 6),
             piece("server_rack", 0.3, 0.2, tint="#3f5f8a"), piece("cabinet", 1.3, 0.2, tint="#3d7a68"), piece("card_file", 2.3, 0.2, tint="#8a5a44"),
             piece("cloud_api", 3.3, 0.2, tint="#4f7a3f"), piece("screen_code", 4.5, 0.4), piece("workbench_gears", 6.7, 0.4),
             robot(1.7, 2.7, "#5dcaa5", "#7fd9b8", .75), robot(4.3, 2.8), robot(7.0, 2.9, "#7d8fa8", "#97a7bd", .75),
             piece("phone_desk", 0.6, 4.3), piece("lab_bench", 5.2, 4.3), piece("plant", 8.0, 4.6)]
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Aquarium, a live office for your AI agent">
<title>Aquarium: a live office for your AI agent, designed by Claude from your own project</title>
<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#17151a"/><stop offset="1" stop-color="#2b241d"/></linearGradient>
<linearGradient id="t" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#ef9f27"/><stop offset=".55" stop-color="#f0c48a"/><stop offset="1" stop-color="#5dcaa5"/></linearGradient></defs>
<rect width="{W}" height="{H}" rx="18" fill="url(#bg)"/>
<g font-family="'Segoe UI', system-ui, -apple-system, Helvetica, Arial, sans-serif">
<text x="64" y="150" font-size="104" font-weight="800" letter-spacing="-2" fill="url(#t)">Aquarium</text>
<text x="68" y="200" font-size="27" font-weight="600" fill="#ece7df">A live office for your AI agent.</text>
<text x="68" y="238" font-size="21" fill="#a39c92">Designed by Claude from your own project:</text>
<text x="68" y="266" font-size="21" fill="#a39c92">your sources, your tools, your sub-agents.</text>
<g font-size="15" font-weight="600">
<rect x="68" y="294" width="118" height="30" rx="15" fill="#2f2a25"/><text x="127" y="314" text-anchor="middle" fill="#f0c48a">Claude Code</text>
<rect x="196" y="294" width="98" height="30" rx="15" fill="#2f2a25"/><text x="245" y="314" text-anchor="middle" fill="#7fd9b8">0 deps</text>
<rect x="304" y="294" width="112" height="30" rx="15" fill="#2f2a25"/><text x="360" y="314" text-anchor="middle" fill="#c4bef5">EN · FR</text>
</g></g>
{"".join(scene)}
</svg>
'''
    (ROOT / "docs" / "assets" / "banner.svg").write_text(svg, encoding="utf-8")
    print("docs/assets/banner.svg", len(svg), "bytes")


if __name__ == "__main__":
    main()
