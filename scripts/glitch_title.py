"""Sinh SVG chữ glitch kiểu Cyberpunk cho README (giống tiêu đề HoanBuCon trên web portfolio).

Chạy:  python scripts/glitch_title.py
Kết quả: assets/glitch-title-{dark,light}.svg  (3 dòng đổi lần lượt)
         assets/glitch-name-{dark,light}.svg   (chữ HoanBuCon, thỉnh thoảng glitch)

Muốn đổi chữ thì sửa PHRASES rồi chạy lại.
"""
import base64
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FONT = ROOT / "assets" / "fonts" / "Cyberpunk.ttf"

PHRASES = ["AI Engineer", "Fullstack Web Developer", "Meme Lord 🐧"]
GLYPHS = "!@#$%^&*<>[]{}|/?~_+=01ΔΨΩΞЖ7"

NAME = "HoanBuCon"
# Kích thước (rộng, cao, cỡ chữ) cho từng loại
SIZES = {"title": (440, 56, 26), "name": (640, 140, 96)}
LETTER_SPACING = "-0.12em"

# Màu lấy từ scifi.css của web (.hero-cyberpunk-title / light-mode)
THEMES = {
    "dark": {"main": "#fcee09", "cyan": "#00f0ff", "magenta": "#ff0055", "glow": 0.55},
    "light": {"main": "#d97706", "cyan": "#0284c7", "magenta": "#e11d48", "glow": 0.35},
}

# Thời lượng (giây)
FRAME = 0.065          # mỗi khung xáo chữ, giống setInterval 65ms trên web
PHRASE_TIME = 3.6      # thời gian mỗi dòng
MID_GLITCH_AT = 1.9    # glitch giữa chừng
# Mức xáo của từng khung: vào (giảm dần), giữa, ra (tăng dần)
IN_PROBS = [0.9, 0.7, 0.5, 0.35, 0.2]
MID_PROBS = [0.4, 0.5, 0.4, 0.3]
OUT_PROBS = [0.4, 0.6, 0.85]
# Độ rung + lệch màu từng khung, theo keyframes cyberTitleGlitch
JITTER = [(-3, 1, 3), (2, -1, -3), (-1, -1, 2), (0, 0, -2), (3, 0, 3)]


def scramble(text, prob, rng):
    return "".join(
        c if c == " " or not c.isascii() or rng.random() >= prob else rng.choice(GLYPHS)
        for c in text
    )


def build_timeline(rng):
    """Trả về danh sách (start, end, text, glitch_index hoặc None)."""
    frames = []
    t = 0.0
    for phrase in PHRASES:
        start = t
        for i, p in enumerate(IN_PROBS):
            frames.append((t, t + FRAME, scramble(phrase, p, rng), i))
            t += FRAME
        mid = start + MID_GLITCH_AT
        frames.append((t, mid, phrase, None))
        t = mid
        for i, p in enumerate(MID_PROBS):
            frames.append((t, t + FRAME, scramble(phrase, p, rng), i + 1))
            t += FRAME
        out_start = start + PHRASE_TIME - FRAME * len(OUT_PROBS)
        frames.append((t, out_start, phrase, None))
        t = out_start
        for i, p in enumerate(OUT_PROBS):
            frames.append((t, t + FRAME, scramble(phrase, p, rng), i + 2))
            t += FRAME
        t = start + PHRASE_TIME
    return frames, t


def build_name_timeline(rng):
    """Chữ đứng yên, glitch 4 khung (xác suất 0.4) ở 2.8s và 7.3s, lặp lại mỗi 11s
    (trên web: lần đầu sau 2.8s, sau đó cách nhau 3.5-7.5s)."""
    total = 11.0
    frames, t = [], 0.0
    for at in (2.8, 7.3):
        frames.append((t, at, NAME, None))
        t = at
        for i in range(4):
            frames.append((t, t + FRAME, scramble(NAME, 0.4, rng), i))
            t += FRAME
    frames.append((t, total, NAME, None))
    return frames, total


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def text_el(text, fill, size, dx=0, dy=0, hide_emoji=False):
    width, height, _ = size
    # Lớp màu lệch thì ẩn emoji (emoji không nhận màu fill) nhưng vẫn giữ độ rộng
    body = ""
    for c in text:
        if hide_emoji and not c.isascii() and c not in GLYPHS:
            body += f'<tspan fill-opacity="0">{esc(c)}</tspan>'
        else:
            body += esc(c)
    return (
        f'<text x="{width / 2 + dx}" y="{height / 2 + dy}" fill="{fill}">{body}</text>'
    )


def build_svg(theme, frames, total, font_b64, size, label, still_text):
    c = THEMES[theme]
    width, height, font_size = size
    css = [
        "@font-face{font-family:'Cyberpunk';"
        f"src:url(data:font/ttf;base64,{font_b64}) format('truetype');}}",
        "text{font-family:'Cyberpunk',monospace;font-size:%dpx;letter-spacing:%s;word-spacing:0.3em;"
        "text-anchor:middle;dominant-baseline:central;white-space:pre;}" % (font_size, LETTER_SPACING),
        ".f{opacity:0;animation-duration:%.3fs;animation-iteration-count:infinite;"
        "animation-timing-function:step-end;}" % total,
        "@media (prefers-reduced-motion:reduce){.f{animation:none;}#still{opacity:1;}}",
    ]
    groups = []
    for i, (start, end, text, g) in enumerate(frames):
        a, b = start / total * 100, end / total * 100
        kf = "0%{opacity:" + ("1" if a <= 0 else "0") + "}"
        if a > 0:
            kf += f"{a:.4f}%{{opacity:1}}"
        kf += f"{b:.4f}%{{opacity:0}}100%{{opacity:0}}"
        css.append(f"@keyframes k{i}{{{kf}}}.k{i}{{animation-name:k{i};}}")
        if g is None:
            inner = text_el(text, c["main"], size)
            groups.append(f'<g class="f k{i}" filter="url(#glow)">{inner}</g>')
        else:
            k = min(1, font_size / 50)  # chữ nhỏ thì rung/lệch màu nhẹ hơn
            jx, jy, split = (v * k for v in JITTER[g % len(JITTER)])
            inner = (
                text_el(text, c["cyan"], size, jx - split, jy, hide_emoji=True)
                + text_el(text, c["magenta"], size, jx + split, jy, hide_emoji=True)
                + text_el(text, c["main"], size, jx, jy)
            )
            groups.append(f'<g class="f k{i}" filter="url(#glowStrong)">{inner}</g>')

    glow = c["glow"]
    k = min(1, font_size / 50)  # chữ nhỏ thì glow nhỏ hơn
    blur, blur_strong = 7 * k, 12 * k
    defs = f"""<defs>
<filter id="glow" x="-20%" y="-50%" width="140%" height="200%">
<feGaussianBlur in="SourceGraphic" stdDeviation="{blur:.1f}" result="b"/>
<feComponentTransfer in="b" result="g"><feFuncA type="linear" slope="{glow}"/></feComponentTransfer>
<feMerge><feMergeNode in="g"/><feMergeNode in="SourceGraphic"/></feMerge>
</filter>
<filter id="glowStrong" x="-20%" y="-50%" width="140%" height="200%">
<feGaussianBlur in="SourceGraphic" stdDeviation="{blur_strong:.1f}" result="b"/>
<feComponentTransfer in="b" result="g"><feFuncA type="linear" slope="{min(glow + 0.3, 1)}"/></feComponentTransfer>
<feMerge><feMergeNode in="g"/><feMergeNode in="SourceGraphic"/></feMerge>
</filter>
</defs>"""
    # Bản tĩnh cho người bật "giảm chuyển động"
    still = f'<g id="still" opacity="0" filter="url(#glow)">{text_el(still_text, c["main"], size)}</g>'
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-label="{esc(label)}">'
        f"<title>{esc(label)}</title>"
        f"<style>{''.join(css)}</style>{defs}{still}{''.join(groups)}</svg>"
    )


def main():
    font_b64 = base64.b64encode(FONT.read_bytes()).decode()
    rng = random.Random(115)  # seed cố định để mỗi lần chạy ra cùng một file
    jobs = [
        ("title", build_timeline(rng), " / ".join(PHRASES), PHRASES[0]),
        ("name", build_name_timeline(rng), NAME, NAME),
    ]
    for kind, (frames, total), label, still in jobs:
        for theme in THEMES:
            out = ROOT / "assets" / f"glitch-{kind}-{theme}.svg"
            svg = build_svg(theme, frames, total, font_b64, SIZES[kind], label, still)
            out.write_text(svg, encoding="utf-8")
            print(f"Wrote {out.relative_to(ROOT)} ({out.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
