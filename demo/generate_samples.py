"""Generate clean sample notebook images for manual upload testing."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def _load_font(size: int):
    for font_name in ["arial.ttf", "segoeui.ttf", "DejaVuSans.ttf"]:
        try:
            return ImageFont.truetype(font_name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def generate_samples(out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    title_font = _load_font(28)
    math_font = _load_font(34)

    # 1. Sample question card
    q_img = Image.new("RGB", (820, 260), color=(250, 250, 248))
    q_draw = ImageDraw.Draw(q_img)
    q_draw.rectangle([16, 16, 804, 244], outline=(180, 190, 210), width=2)
    q_draw.text((40, 42), "Class 10 Mathematics - Linear Equations", fill=(70, 80, 110), font=title_font)
    q_draw.text((40, 120), "Q1. Solve for x:   2(x + 3) = 14", fill=(20, 24, 38), font=math_font)
    q_img.save(out_dir / "question_linear.png")

    # 2. Sample ruled-notebook student attempt
    a_img = Image.new("RGB", (820, 420), color=(252, 251, 244))
    a_draw = ImageDraw.Draw(a_img)
    # Notebook margin line and ruled horizontal lines
    a_draw.line([(95, 0), (95, 420)], fill=(230, 140, 140), width=2)
    for y in range(70, 400, 68):
        a_draw.line([(20, y), (800, y)], fill=(200, 218, 240), width=1)

    ink = (25, 45, 115)
    a_draw.text((120, 32), "Step 1:   2(x + 3) = 14", fill=ink, font=math_font)
    a_draw.text((120, 100), "Step 2:   2x + 3 = 14", fill=ink, font=math_font)
    a_draw.text((120, 168), "Step 3:   2x = 11", fill=ink, font=math_font)
    a_draw.text((120, 236), "Step 4:   x = 5.5", fill=ink, font=math_font)
    a_img.save(out_dir / "attempt_linear.png")


if __name__ == "__main__":
    target = Path(__file__).resolve().parent / "sample_images"
    generate_samples(target)
    print(f"Generated sample images in {target}")
