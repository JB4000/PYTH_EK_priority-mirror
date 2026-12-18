from PIL import Image, ImageDraw

WIDTH = 900
HEIGHT = 350


def create_matrix() -> Image.Image:
    image = Image.new("RGB", (WIDTH, HEIGHT), "white")
    draw = ImageDraw.Draw(image)

    draw.line((WIDTH // 2, 0, WIDTH // 2, HEIGHT), fill="gray", width=2)
    draw.line((0, HEIGHT // 2, WIDTH, HEIGHT // 2), fill="gray", width=2)

    return image


def pixels_to_scores(x: int, y: int, width: int, height: int) -> tuple[int, int]:
    urgency = round(100 - x / width * 100)
    importance = round(100 - y / height * 100)

    return urgency, importance


def scores_to_pixels(urgency: int, importance: int) -> tuple[int, int]:
    x = round((100 - urgency) / 100 * WIDTH)
    y = round((100 - importance) / 100 * HEIGHT)

    return x, y


def draw_priority(image: Image.Image, name: str, urgency: int, importance: int) -> None:
    draw = ImageDraw.Draw(image)

    x, y = scores_to_pixels(urgency, importance)

    left, top, right, bottom = draw.textbbox((0, 0), name, font_size=22, anchor="mm")

    padding = 5

    x = max(padding - left, min(x, WIDTH - right - padding))
    y = max(padding - top, min(y, HEIGHT - bottom - padding))

    draw.text(
        (x, y),
        name,
        fill="black",
        font_size=22,
        anchor="mm",
        stroke_width=2,
        stroke_fill="white",
    )
