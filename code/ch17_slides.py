# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Five pictures to stand in for a reader's photographs.

The chapter's renderer works on whatever is in a folder, and the
pictures it worked on here are drawn by this file so that anybody can
reproduce the run without needing anybody's photographs and without
a licence question. Each one is a plain 1280 by 720 card carrying its
own number, which is enough to see in a video that the order came out
right.

    py -X utf8 ch17_slides.py $HOME/ch17/slides 5
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

SIZE = (1280, 720)
BANDS = [(31, 41, 55), (29, 78, 216), (4, 120, 87), (180, 83, 9),
         (71, 85, 105)]
FONT = r"C:\Windows\Fonts\arialbd.ttf"


def card(number, total, folder):
    picture = Image.new("RGB", SIZE, BANDS[(number - 1) % len(BANDS)])
    pen = ImageDraw.Draw(picture)
    try:
        big = ImageFont.truetype(FONT, 220)
        small = ImageFont.truetype(FONT, 44)
    except OSError:
        big = small = ImageFont.load_default()
    pen.text((SIZE[0] / 2, SIZE[1] / 2 - 30), str(number), font=big,
             fill=(255, 255, 255), anchor="mm")
    # Near the top, because the renderer burns its caption across the
    # bottom and the first run had the two sitting on each other.
    pen.text((SIZE[0] / 2, 110), "picture %d of %d" % (number, total),
             font=small, fill=(229, 231, 235), anchor="mm")
    pen.rectangle([40, 40, SIZE[0] - 40, SIZE[1] - 40],
                  outline=(255, 255, 255), width=3)
    path = os.path.join(folder, "slide-%03d.png" % number)
    picture.save(path)
    return path, os.path.getsize(path)


def main(folder, total):
    os.makedirs(folder, exist_ok=True)
    for number in range(1, total + 1):
        path, size = card(number, total, folder)
        print("%s  %d bytes" % (os.path.basename(path), size))


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 5)
