"""Headphone ghost sprites for the dotfiles terminal, two pixels per cell."""
from time import monotonic

from scripts.pixel_art import PixelArt


# Ivory face, lavender shadows, purple headphones and a mint keyboard.
COLORS = {".": -1, "w": 230, "s": 183, "p": 99, "v": 57, "h": 147,
          "b": 211, "k": 234, "m": 86, "d": 30, "y": 215}
BODY = (
    ".......pppppp.........",
    ".....pphhhhhhpp.......",
    "....phhvvvvvvhhp......",
    "...phvwwwwwwssvhp.....",
    "..phvwwwwwwwwwsvhp....",
    "..pvwwwwwwwwwwwsvp....",
    ".ppwwwwwwwwwwwwpppv...",
    ".hpwwkkwwwkkwwphhhpv..",
    ".hpwwkkwwwkkwwphhppv..",
    ".ppwbwwwwwwwbbphpppv..",
    ".vvwwwwwwwwwwwvppvv...",
    "...swwwwwwwwwwwvvss...",
    "...wwwwwwwwwwwwwwss...",
    "..wwwwwwwwwwwwwwwwss..",
    "..wswwwwwwwwwwwwwwwws.",
    "....swwsswwwwsswwwss..",
    ".....ss..ssss..sss....",
)
SMALL = (
    "...pppp....",
    "..phwwhp...",
    ".pwwwwwwp..",
    ".pwkwkwppv.",
    ".pwwwwwppv.",
    "..wswwsws..",
)


def tick():
    return int(monotonic() * 6)


def frame(mood, step, small=False):
    """Use a constant bounding box so even the highest bounce clears the old frame."""
    rows = [list(line) for line in (SMALL if small else BODY)]
    if small:
        if step == 10:
            rows[3][3:6] = "www"
        if step % 4 < 2:
            rows[5][8:11] = "wws"
        return tuple("".join(row) for row in rows)
    if mood == "happy":
        rows[7][4:12] = "wkkwwwkk"
        rows[8][4:13] = "kwwkwkwwk"
        rows[11][7:10] = "kkk"
        rows[12][8] = "b"
        rows[2 if step % 4 < 2 else 4][20] = "y"
        rows[4 if step % 4 < 2 else 2][0] = "m"
    elif mood == "error":
        rows[7][9:12] = "kkk"
        rows[8][9:12] = "kwk"
        rows[11][7:10] = "kkk"
        rows[12][7:10] = "kwk"
        rows[0][18:21] = "yyy"
        rows[1][20] = "y"
        rows[2][19] = "y"
        rows[4][19] = "y"
    elif step == 10:
        rows[7][5:12] = "wwwwwww"
    if mood == "typing":
        rows[13][2:15] = "swwsssssswwss"
        rows[14][1:15] = "ddmmdmmdmmdmmd"
        rows[15][0:15] = "dmmdmmdmmdmmddd"
        rows[16][0:15] = "ddddddddddddddd"
        x = 2 if step % 2 else 9
        rows[14][x:x + 2] = "ww"
        rows[15][x:x + 2] = "yy"
        top = 1
    else:
        top = (0, 0, 1, 2, 2, 1)[step % 6]
        if step % 6 < 3:
            rows[13][18:21] = "www"
            rows[14][19:22] = "ws."
    blank = "." * len(BODY[0])
    return (blank,) * top + tuple("".join(row) for row in rows) + (blank,) * (3 - top)


class Ghost:
    def __init__(self, art: PixelArt):
        self.art = art
        self.images = {}
        self.palette = COLORS if art.color else {
            tone: -1 if tone in ".k" else 7 for tone in COLORS
        }

    def draw(self, window, y, x, mood="idle", *, small=False):
        key = (mood, tick() % 12, small)
        if key not in self.images:
            self.images[key] = self.art.render(frame(*key), self.palette)
        self.art.paint(window, self.images[key], y, x)
