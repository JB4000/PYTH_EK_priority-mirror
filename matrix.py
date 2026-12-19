from PIL import Image, ImageDraw

WIDTH = 1000
HEIGHT = 330
FONT_SIZE = 18
LABEL_GAP = 5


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


def labels_overlap(
    first: tuple[int, int, int, int],
    second: tuple[int, int, int, int],
) -> bool:
    left_a, top_a, right_a, bottom_a = first
    left_b, top_b, right_b, bottom_b = second

    return left_a < right_b and right_a > left_b and top_a < bottom_b and bottom_a > top_b


def reference_offset(
    boundary: tuple[int, int, int, int],
    editable_boundaries: list[tuple[int, int, int, int]],
) -> int:
    left, top, right, bottom = boundary

    for editable in editable_boundaries:
        if not labels_overlap(boundary, editable):
            continue

        _, editable_top, _, editable_bottom = editable

        offset_above = editable_top - bottom - LABEL_GAP
        offset_below = editable_bottom - top + LABEL_GAP

        for offset in (offset_above, offset_below):
            new_boundary = (
                left,
                top + offset,
                right,
                bottom + offset,
            )

            if new_boundary[1] < 5 or new_boundary[3] > HEIGHT - 5:
                continue

            if not any(labels_overlap(new_boundary, other) for other in editable_boundaries):
                return offset

        return 0

    return 0


def draw_priority(
    image: Image.Image,
    name: str,
    urgency: int,
    importance: int,
    selected: bool = False,
    reference: bool = False,
    editable_boundaries: list[tuple[int, int, int, int]] | None = None,
    measure_only: bool = False,
) -> tuple[int, int, int, int]:
    draw = ImageDraw.Draw(image)

    x, y = scores_to_pixels(urgency, importance)

    left, top, right, bottom = draw.textbbox((0, 0), name, font_size=FONT_SIZE, anchor="mm")

    padding = 5

    x = max(padding - left, min(x, WIDTH - right - padding))
    y = max(padding - top, min(y, HEIGHT - bottom - padding))

    boundary = (x + left, y + top, x + right, y + bottom)

    if measure_only:
        return boundary

    if reference and editable_boundaries is not None:
        y += reference_offset(boundary, editable_boundaries)

    if selected:
        draw.rounded_rectangle(
            (x + left - 4, y + top - 4, x + right + 4, y + bottom + 4),
            radius=4,
            fill="black",
        )

    if selected:
        color = "white"
    elif reference:
        color = "#888888"
    else:
        color = "black"

    draw.text(
        (x, y),
        name,
        fill=color,
        font_size=FONT_SIZE,
        anchor="mm",
        stroke_width=0 if selected else 2,
        stroke_fill="white",
    )

    return x + left, y + top, x + right, y + bottom
