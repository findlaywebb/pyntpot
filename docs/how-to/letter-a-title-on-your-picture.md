# Letter a title on your own picture

Write a title in the hand over a picture you already have: a photograph, a scan or a
painting made in another program. The picture stays as it is. Only the lettering is laid
over it.

**Before you start:** work through [Letter a name](../tutorials/paint-a-watercolour/letter-a-name.md).
This guide shows where a picture of your own goes in; it does not teach `Hand`, `Setting` or
`letter_over` again. To letter along a line you choose, over a painting made with pyntpot,
see [Paint your own shapes](paint-your-own-shapes.md). For an engraver's letters or a
naturalist's hand, see [Letter in a period face](letter-in-a-period-face.md). `pyntpot letter` writes
a word on paper of its own, and not on a picture.

## Steps

1. Read the picture as an array. `letter_over` takes `(height, width, 3)` floats from 0 to 1.
    Pillow reads any common file, and `convert("RGB")` makes a greyscale, palette or
    transparent picture three-channel first:

    <!-- from examples/how_to_title_on_picture.py -->
    ```python
        with Image.open(picture) as image:
            pixels = np.asarray(image.convert("RGB"), np.float32) / 255
    ```

2. Set the title. A `Setting` with an `anchor` and `align="middle"` is written flat, with
    the middle of the name over the anchor's x and its baseline on the anchor's y. Size it
    from the picture's height, so it grows with the picture. Write it with the hand, and lay
    it over the picture:

    <!-- from examples/how_to_title_on_picture.py -->
    ```python
    def title_picture(picture: np.ndarray, title: str, *, ink: str = "label") -> np.ndarray:
        """Return the picture, `(h, w, 3)` in 0 to 1, with `title` written along its foot, centred.

        Args:
            picture: The picture, not written into.
            title: What to write.
            ink: The ink the letters are written in: `"label"`, the nib's own dark ink, or a
                `#rrggbb`. Choose a light one for a dark foot.
        """
        height, width = picture.shape[:2]
        hand = Hand(FaceStyle(), HandStyle())
        setting = Setting(
            title,
            SIZE * height,
            anchor=(width / 2, BASELINE * height),
            align="middle",
            ink=ink,
        )
        marks = hand.write(setting, hand.generator(SEED))
        return letter_over(picture, marks, gran_px=GRAN_PX)
    ```

    `letter_over` returns a new array and does not write into the one you gave it. `gran_px` is
    the size, in the picture's pixels, of the grain the ink settles into. There is no default
    for it, and a few pixels suits most pictures.

3. Choose the ink for the ground. The default ink is dark, and reads on a light foot. On a
    dark one it is hard to see, so pass `ink="#fff6e0"`, or any `#rrggbb`. From the command line
    of the script that is `--ink '#fff6e0'`.

    ![Two small painted pictures of a fell over a lake, one pale and one dark, each with Rydal Water written on the lake in two inks. The default ink is plain on the pale lake and nearly lost on the dark one. The cream ink is weak on the pale lake and clear on the dark one.](../images/how-to/title-inks.webp)

    *Painted by `examples/lettering_comparisons.py` (figure title-inks), with the title's size, place and inks as in this guide.*

4. Save the result. `save_image` writes the array as a PNG, with a seed for its dither:

    <!-- from examples/how_to_title_on_picture.py -->
    ```python
        save_image(title_picture(pixels, title, ink=ink), path, seed=SEED)
    ```

## Result

Run `examples/how_to_title_on_picture.py` with your picture, an output directory and the
title:

```bash
uv run python examples/how_to_title_on_picture.py picture.png out/ "Rydal Water"
```

It writes `out/titled.png`, the same size as your picture, with the title centred near its
foot, in the hand, set at 12 per cent of the picture's height. The rows above the title's
own are as they were.

## When it goes wrong

- The title cannot be read: the ink is close to the ground's colour. Choose a light ink for a
  dark picture, as in step 3, or move the title with `BASELINE` to a quieter part of the
  picture.
- The title runs off both edges: it is wider than the picture. `Hand.measure(title, size)`
  returns its width and height, so you can shrink `SIZE` to fit. Nothing warns you.
- The picture comes out unchanged: the title is empty.
- `ValueError: image must be (h, w, 3), got shape (320, 480, 4)`: the picture has four
  channels, or is `(height, width)` alone. Convert it with `convert("RGB")`, as step 1
  does.
- A letter is missing from the title, and a warning in the log names it: the face has no glyph for it
  ([Use another font](use-another-font.md)).
