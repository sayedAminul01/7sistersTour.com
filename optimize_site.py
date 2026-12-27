import re
from pathlib import Path
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent
IMG_DIR = ROOT / "images"
HERO_STEMS = {"h1", "h2", "h3", "h4", "dawki", "jangWater"}

cname_txt = ROOT / "CNAME.txt"
cname_file = ROOT / "CNAME"
if cname_txt.exists():
    content = cname_txt.read_text(encoding="utf-8").strip() or "7sisterstour.com"
    cname_file.write_text(content + "\n", encoding="utf-8")
    cname_txt.unlink()
    print("Renamed CNAME.txt -> CNAME")

old_bytes = 0
new_bytes = 0
converted_map = {}

dup_name = "WhatsApp Image 2026-05-26 at 01.23.47.jpeg"
dup_wa = IMG_DIR / dup_name
if dup_wa.exists():
    old_bytes += dup_wa.stat().st_size
    dup_wa.unlink()
converted_map[dup_name] = "27.webp"
converted_map[dup_name.replace(" ", "%20")] = "27.webp"

for img_path in sorted(IMG_DIR.iterdir()):
    if not img_path.is_file() or img_path.suffix.lower() not in {".png", ".jpg", ".jpeg"}:
        continue
    if img_path.name.startswith("og-"):
        continue

    old_bytes += img_path.stat().st_size
    max_dim = 1360 if img_path.stem in HERO_STEMS else 1080
    quality = 74 if img_path.stem in HERO_STEMS else 72

    with Image.open(img_path) as im:
        im = ImageOps.exif_transpose(im)
        if im.mode == "RGBA":
            bg = Image.new("RGB", im.size, (255, 255, 255))
            bg.paste(im, mask=im.split()[3])
            im = bg
        elif im.mode != "RGB":
            im = im.convert("RGB")

        im.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)

        if img_path.stem in {"h1", "dawki"}:
            og_jpg = IMG_DIR / f"og-{img_path.stem}.jpg"
            og_im = im.copy()
            og_im.thumbnail((1200, 630), Image.Resampling.LANCZOS)
            og_im.save(og_jpg, "JPEG", quality=78, optimize=True)
            new_bytes += og_jpg.stat().st_size

        webp_path = IMG_DIR / f"{img_path.stem}.webp"
        im.save(webp_path, "WEBP", quality=quality, method=6)
        new_bytes += webp_path.stat().st_size
        converted_map[img_path.name] = webp_path.name

    img_path.unlink()

for html_path in sorted(ROOT.glob("*.html")):
    html = html_path.read_text(encoding="utf-8")
    html = html.replace("https://7sisterstour.com/images/h1.png", "https://7sisterstour.com/images/og-h1.jpg")
    html = html.replace("https://7sisterstour.com/images/dawki.png", "https://7sisterstour.com/images/og-dawki.jpg")

    for old_name, new_name in converted_map.items():
        html = html.replace(f"images/{old_name}", f"images/{new_name}")

    if html_path.name == "index.html":
        html = re.sub(
            r'<div class="hero-slide" style="background-image:\s*url\(\'(\./images/[^\']+)\'\)"></div>',
            r'<div class="hero-slide" data-bg="\1"></div>',
            html,
        )

    html_path.write_text(html, encoding="utf-8")

script_path = ROOT / "script.js"
if script_path.exists():
    js = script_path.read_text(encoding="utf-8")
    target = "slides[currentSlide]?.classList.add('active');"
    lazy_snippet = (
        "if (slides[currentSlide]?.dataset.bg) {\n"
        "        slides[currentSlide].style.backgroundImage = `url('${slides[currentSlide].dataset.bg}')`;\n"
        "        delete slides[currentSlide].dataset.bg;\n"
        "      }\n"
        "      slides[currentSlide]?.classList.add('active');"
    )
    if target in js and "dataset.bg" not in js:
        js = js.replace(target, lazy_snippet, 1)
        script_path.write_text(js, encoding="utf-8")

print(f"Success! Images shrunk from {old_bytes / (1024*1024):.2f} MB -> {new_bytes / (1024*1024):.2f} MB")