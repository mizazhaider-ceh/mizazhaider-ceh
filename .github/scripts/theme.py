"""Light (white-canvas) edition of the MIH X01 asset kit.

Every SVG is authored once in the dark palette; to_light() re-tones it for a
white canvas: emerald instead of neon (so accents keep WCAG-level contrast on
white), graphite-metal headings instead of silver, soft off-white panels.
"""
import re

# whole-gradient swaps (matched by id)
GRADIENTS = {
    "silver": '<stop offset="0" stop-color="#3B4540"/><stop offset=".46" stop-color="#1F2622"/><stop offset=".54" stop-color="#0B0F0D"/><stop offset="1" stop-color="#2C3530"/>',
    "gold": '<stop offset="0" stop-color="#D99A1E"/><stop offset=".46" stop-color="#B7791F"/><stop offset=".54" stop-color="#7C4A0C"/><stop offset="1" stop-color="#A86A12"/>',
    "bronze": '<stop offset="0" stop-color="#B8733A"/><stop offset=".46" stop-color="#9A5B23"/><stop offset=".54" stop-color="#6B3A12"/><stop offset="1" stop-color="#8C5226"/>',
    "panel": '<stop offset="0" stop-color="#FFFFFF"/><stop offset="1" stop-color="#F2F6F3"/>',
}

COLORS = [
    # canvas + surfaces
    ("#0D1117", "#FFFFFF"), ("#050705", "#FFFFFF"),
    ("#0A1A0F", "#E8F6EC"), ("#08150C", "#EDF8F0"), ("#08180D", "#E9F7ED"),
    ("#101612", "#F2F5F3"), ("#0C120E", "#F6F8F7"), ("#0A0F0B", "#F7FAF8"), ("#1A1E25", "#E3E9E5"),
    ("#2E382F", "#D3DCD6"),                       # borders
    # text
    ("#FAFCFA", "#0D1117"), ("#F0F4F1", "#1F2328"), ("#E4EAE6", "#2D3631"), ("#BAC4BD", "#57625B"),
    ("#C9CED6", "#8C968F"), ("#D3D8DF", "#1F2328"),
    # accents: neon -> emerald (readable on white)
    ("#5CFF7E", "#15A046"), ("#1FC94A", "#14823A"), ("#ACFFBA", "#0E8A36"),
    ("#6B776F", "#9AA59E"),
    # secondary accents -> deeper tones that stay readable on white
    ("#F5C451", "#B7791F"), ("#D7DEE6", "#475569"), ("#E2A06B", "#9A5B23"), ("#22D3EE", "#0E7490"),
    ("#A78BFA", "#6D28D9"), ("#FBBF24", "#B45309"), ("#FF5C6C", "#BE123C"), ("#4CA3FF", "#1D4ED8"),
]


def to_light(svg: str) -> str:
    for gid, stops in GRADIENTS.items():
        svg = re.sub(rf'(<linearGradient id="{gid}"[^>]*>).*?(</linearGradient>)', rf"\g<1>{stops}\g<2>", svg, flags=re.S)
    for a, b in COLORS:
        svg = svg.replace(a, b).replace(a.lower(), b)
    # dot texture + sheen: dark ink instead of white haze
    svg = svg.replace('fill="#fff" opacity=".045"', 'fill="#0D1117" opacity=".06"')
    svg = svg.replace('stop-color="#fff" stop-opacity=".07"', 'stop-color="#16A34A" stop-opacity=".06"')
    svg = svg.replace('fill="#fff" opacity=".035"', 'fill="#000" opacity=".02"')
    return svg
