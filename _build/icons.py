"""Self-hosted icon fonts holding only the icons this site uses.

    python _build/icons.py --check
        List icons used on pages that css/icons.css does not have. Run after
        adding a new icon: a missing one shows as an empty space.

    python _build/icons.py --source <unpacked @fortawesome/fontawesome-free 6.5.1 folder>
        Rebuild css/icons.css and fonts/icons-*.woff2. Needs fonttools and brotli.

Icons by Font Awesome Free (https://fontawesome.com), see fonts/LICENSE-icons.txt.
The font licence reserves the name "Font Awesome" for unmodified files, so the
trimmed fonts are renamed "RR Icons".
"""
import argparse
import pathlib
import re
import shutil
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
CSS_OUT = ROOT / "css" / "icons.css"
FONT_DIR = ROOT / "fonts"
VERSION = "1"  # bump after a rebuild so caches fetch the new fonts

STYLE_TOKENS = {"fa": "solid", "fas": "solid", "fa-solid": "solid",
                "far": "regular", "fa-regular": "regular",
                "fab": "brands", "fa-brands": "brands"}
FONTS = {"solid": ("fa-solid-900.ttf", "RR Icons", 900),
         "regular": ("fa-regular-400.ttf", "RR Icons", 400),
         "brands": ("fa-brands-400.ttf", "RR Icons Brands", 400)}

# Included even if unused today, so new posts can use the common ones without a rebuild.
EXTRA_SOLID = """check xmark times bars link arrow-right arrow-left arrow-up chevron-down chevron-right
chevron-left chevron-up circle-check check-circle circle-info info-circle triangle-exclamation
envelope phone location-dot map-marker-alt calendar calendar-alt clock user users star quote-left
chart-line chart-bar magnifying-glass search globe code rocket lightbulb bolt shield-alt database
mobile-alt desktop bullseye handshake list book tag tags download external-link-alt share-alt
paper-plane thumbs-up question-circle home newspaper pen cog sun moon""".split()
EXTRA_BRANDS = "whatsapp linkedin linkedin-in github x-twitter twitter youtube medium google instagram".split()


def site_files():
    for pattern in ("*.html", "blog/*.html", "services/*.html", "js/*.js"):
        yield from ROOT.glob(pattern)


def scan():
    """Return ({style: names used with it}, every fa-* token seen anywhere)."""
    used = {"solid": set(), "regular": set(), "brands": set()}
    tokens = set()
    for path in site_files():
        text = path.read_text(encoding="utf-8", errors="replace")
        tokens.update(re.findall(r"(?<![\w-])fa-[a-z0-9]+(?:-[a-z0-9]+)*", text))
        for _, value in re.findall(r"""class\s*=\s*(\\?["'])(.*?)\1""", text):
            parts = value.split()
            styles = {STYLE_TOKENS[p] for p in parts if p in STYLE_TOKENS}
            for style in styles:
                used[style].update(p[3:] for p in parts if p.startswith("fa-") and p not in STYLE_TOKENS)
    return used, tokens


def blocks(css):
    """Split CSS into (prelude, body) pairs, keeping nested bodies whole."""
    i = 0
    while True:
        start = css.find("{", i)
        if start < 0:
            return
        depth, j = 1, start + 1
        while depth:
            depth += {"{": 1, "}": -1}.get(css[j], 0)
            j += 1
        yield css[i:start].strip(), css[start + 1:j - 1].strip()
        i = j


def codepoints(css):
    table = {}
    for selector, body in blocks(css):
        content = re.search(r'content:\s*"(\\[0-9a-fA-F]+|\\.|[^"\\])"', body)
        if not content:
            continue
        raw = content.group(1)
        if raw.startswith("\\") and re.fullmatch(r"\\[0-9a-fA-F]+", raw):
            value = int(raw[1:], 16)
        else:
            value = ord(raw[-1])
        for name in re.findall(r"\.fa-([a-z0-9-]+)::?before", selector):
            table[name] = value
    return table


def filter_css(css, keep):
    out, keyframes = [], {}
    for prelude, body in blocks(css):
        if prelude.startswith("@font-face"):
            continue
        if "keyframes" in prelude:
            keyframes[prelude] = body
            continue
        if prelude.startswith("@media"):
            inner = filter_css(body, keep)
            if inner:
                out.append(f"{prelude}{{{inner}}}")
            continue
        selectors = [s.strip() for s in prelude.split(",")]
        selectors = [s for s in selectors if all(c in keep for c in re.findall(r"\.(fa[a-z0-9-]*)", s))]
        if selectors:
            out.append(f"{','.join(selectors)}{{{body}}}")
    text = "".join(out)
    for prelude, body in keyframes.items():
        if prelude.split()[-1] in text:
            text += f"{prelude}{{{body}}}"
    return text


def build(source):
    from fontTools import subset
    from fontTools.ttLib import TTFont

    css = re.sub(r"/\*.*?\*/", "", (source / "css" / "all.css").read_text(encoding="utf-8"), flags=re.S)
    table = codepoints(css)
    used, tokens = scan()
    used["solid"].update(n for n in EXTRA_SOLID if n in table)
    used["brands"].update(n for n in EXTRA_BRANDS if n in table)
    # Names set from JavaScript carry no style class next to them.
    styled = set().union(*used.values())
    used["solid"].update(t[3:] for t in tokens if t[3:] in table and t[3:] not in styled)

    FONT_DIR.mkdir(exist_ok=True)
    CSS_OUT.parent.mkdir(exist_ok=True)
    faces, missing = [], []
    for style, (filename, family, weight) in FONTS.items():
        font = TTFont(source / "webfonts" / filename)
        cmap = font.getBestCmap()
        wanted = set()
        for name in sorted(used[style]):
            if name not in table:
                continue  # size and animation helpers such as fa-lg
            if table[name] in cmap:
                wanted.add(table[name])
            else:
                missing.append(f"{style}: fa-{name}")
        options = subset.Options()
        options.flavor = "woff2"
        options.name_IDs = ["*"]
        options.name_languages = ["*"]
        options.notdef_outline = True
        if not wanted:
            (FONT_DIR / f"icons-{style}.woff2").unlink(missing_ok=True)
            continue
        subsetter = subset.Subsetter(options)
        subsetter.populate(unicodes=wanted)
        subsetter.subset(font)
        new_name = f"RR Icons {style.title()}"
        for record in font["name"].names:
            if record.nameID in (1, 4, 16):
                record.string = new_name
            elif record.nameID in (3, 6):
                record.string = new_name.replace(" ", "")
        font.flavor = "woff2"
        out = FONT_DIR / f"icons-{style}.woff2"
        font.save(out)
        faces.append(f'@font-face{{font-family:"{family}";font-style:normal;font-weight:{weight};'
                     f'font-display:block;src:url("/fonts/{out.name}?v={VERSION}") format("woff2")}}')
        print(f"{out.name}: {len(wanted)} icons, {out.stat().st_size / 1024:.1f} KB")

    keep = tokens | set(STYLE_TOKENS) | {f"fa-{n}" for names in used.values() for n in names}
    body = filter_css(css, keep)
    body = body.replace("Font Awesome 6 Free", "RR Icons").replace("Font Awesome 6 Brands", "RR Icons Brands")
    body = re.sub(r"\s+", " ", body)
    body = re.sub(r"\s*([{};:,])\s*(?![^\"]*\"[;}])", r"\1", body)
    header = ("/* Subset of Font Awesome Free 6.5.1 (https://fontawesome.com/license/free). Icons: CC BY 4.0, "
              "fonts: SIL OFL 1.1, code: MIT. Built by _build/icons.py. */\n")
    CSS_OUT.write_text(header + "".join(faces) + body + "\n", encoding="utf-8", newline="\n")
    shutil.copyfile(source / "LICENSE.txt", FONT_DIR / "LICENSE-icons.txt")
    print(f"css/icons.css: {CSS_OUT.stat().st_size / 1024:.1f} KB")
    if missing:
        print("Not in the free font (these show blank):", ", ".join(missing))


def check():
    css = CSS_OUT.read_text(encoding="utf-8")
    have = set(re.findall(r"\.fa-([a-z0-9-]+)::?before", css))
    used, _ = scan()
    if used["regular"] and "icons-regular" not in css:
        print("Regular style icons are used but no regular font is built. Rebuild with --source.")
        return 1
    helpers = re.compile(r"(\d+x|xs|sm|lg|xl|2xs|2xl|fw|spin|pulse|beat|bounce|fade|flip|shake|ul|li|inverse|stack.*|rotate.*|border|pull.*)$")
    lacking = sorted(n for names in used.values() for n in names if n not in have and not helpers.match(n))
    if lacking:
        print("Missing from css/icons.css:", ", ".join(lacking))
        return 1
    print("All icons used on the site are in css/icons.css")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--source", type=pathlib.Path)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--extra-path", help="folder holding the brotli module, if not installed")
    args = parser.parse_args()
    if args.extra_path:
        sys.path.append(args.extra_path)
    if args.source:
        build(args.source)
    elif args.check:
        sys.exit(check())
    else:
        parser.print_help()
