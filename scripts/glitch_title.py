"""Sinh SVG chữ glitch kiểu Cyberpunk cho README (giống tiêu đề HoanBuCon trên web portfolio).

Chạy:  python scripts/glitch_title.py
Kết quả: assets/glitch-title-dark.svg và assets/glitch-title-light.svg

Muốn đổi chữ thì sửa PHRASES rồi chạy lại.
"""
import base64
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FONT = ROOT / "assets" / "fonts" / "Cyberpunk.ttf"

PHRASES = ["AI Engineer", "Fullstack Web Developer", "Meme Lord 🐧"]
GLYPHS = "!@#$%^&*<>[]{}|/?~_+=01ΔΨΩΞЖ7"

WIDTH, HEIGHT = 800, 100
FONT_SIZE = 50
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


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def text_el(text, fill, dx=0, dy=0, hide_emoji=False):
    # Lớp màu lệch thì ẩn emoji (emoji không nhận màu fill) nhưng vẫn giữ độ rộng
    body = ""
    for c in text:
        if hide_emoji and not c.isascii() and c not in GLYPHS:
            body += f'<tspan fill-opacity="0">{esc(c)}</tspan>'
        else:
            body += esc(c)
    return (
        f'<text x="{WIDTH / 2 + dx}" y="{HEIGHT / 2 + dy}" fill="{fill}">{body}</text>'
    )


def build_svg(theme, frames, total, font_b64):
    c = THEMES[theme]
    css = [
        "@font-face{font-family:'Cyberpunk';"
        f"src:url(data:font/ttf;base64,{font_b64}) format('truetype');}}",
        "text{font-family:'Cyberpunk',monospace;font-size:%dpx;letter-spacing:%s;word-spacing:0.3em;"
        "text-anchor:middle;dominant-baseline:central;white-space:pre;}" % (FONT_SIZE, LETTER_SPACING),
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
            inner = text_el(text, c["main"])
            groups.append(f'<g class="f k{i}" filter="url(#glow)">{inner}</g>')
        else:
            jx, jy, split = JITTER[g % len(JITTER)]
            inner = (
                text_el(text, c["cyan"], jx - split, jy, hide_emoji=True)
                + text_el(text, c["magenta"], jx + split, jy, hide_emoji=True)
                + text_el(text, c["main"], jx, jy)
            )
            groups.append(f'<g class="f k{i}" filter="url(#glowStrong)">{inner}</g>')

    glow = c["glow"]
    defs = f"""<defs>
<filter id="glow" x="-20%" y="-50%" width="140%" height="200%">
<feGaussianBlur in="SourceGraphic" stdDeviation="7" result="b"/>
<feComponentTransfer in="b" result="g"><feFuncA type="linear" slope="{glow}"/></feComponentTransfer>
<feMerge><feMergeNode in="g"/><feMergeNode in="SourceGraphic"/></feMerge>
</filter>
<filter id="glowStrong" x="-20%" y="-50%" width="140%" height="200%">
<feGaussianBlur in="SourceGraphic" stdDeviation="12" result="b"/>
<feComponentTransfer in="b" result="g"><feFuncA type="linear" slope="{min(glow + 0.3, 1)}"/></feComponentTransfer>
<feMerge><feMergeNode in="g"/><feMergeNode in="SourceGraphic"/></feMerge>
</filter>
</defs>"""
    # Bản tĩnh cho người bật "giảm chuyển động"
    still = f'<g id="still" opacity="0" filter="url(#glow)">{text_el(PHRASES[0], c["main"])}</g>'
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" '
        f'viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-label="{esc(" / ".join(PHRASES))}">'
        f"<title>{esc(' / '.join(PHRASES))}</title>"
        f"<style>{''.join(css)}</style>{defs}{still}{''.join(groups)}</svg>"
    )


def main():
    rng = random.Random(115)  # seed cố định để mỗi lần chạy ra cùng một file
    frames, total = build_timeline(rng)
    font_b64 = base64.b64encode(FONT.read_bytes()).decode()
    for theme in THEMES:
        out = ROOT / "assets" / f"glitch-title-{theme}.svg"
        out.write_text(build_svg(theme, frames, total, font_b64), encoding="utf-8")
        print(f"Wrote {out.relative_to(ROOT)} ({out.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
