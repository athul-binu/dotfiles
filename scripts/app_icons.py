"""Original pixel-art motifs for the setup choices.

Dots leave the surface visible. The other cells specify accent, highlight,
and shade. Each motif is centered inside a 12-pixel square when rendered.
"""

PALETTES = {
    "amber": (215, 229, 130),
    "blue": (75, 159, 25),
    "coral": (209, 217, 124),
    "cyan": (81, 195, 31),
    "lavender": (147, 189, 62),
    "mint": (86, 194, 35),
    "silver": (250, 255, 102),
    "violet": (141, 183, 98),
}

APP_ICONS = {
    "ghostty": ("lavender", """
...aaaa...
..aahhaa..
.aahhhhaa.
.aa.aa.aa.
aahhhhhhaa
aahhhhhhaa
aahhhhhhsa
aahsahsasa
aa..a...aa
s........s
"""),
    "starship": ("mint", """
.......hh.
......haa.
.....haaha
....haaaha
...haaaah.
..haaaah..
..aaaas...
.aa.saa...
.a...sa...
..h.......
"""),
    "shell": ("mint", """
aaaaaaaaaa
ahaaaaaaas
a........s
a.a......s
a..a.....s
a...a....s
a..a.aaa.s
a.a......s
a........s
ssssssssss
"""),
    "tools": ("amber", """
aa....aa..
aas..saa..
aas.ss....
.aaaa.....
..aaaa....
...aaaa...
....aaaa..
.....aaaa.
......ahas
.......ss.
"""),
    "cli-essentials": ("cyan", """
..aaaa....
.aahhaa...
aa....aa..
a......a..
a..aa..a..
aa....aa..
.aaaaaass.
..aaaa.ss.
........ss
.........s
"""),
    "uv": ("violet", """
..........
..........
aa..aa..aa
aa..aa..aa
aa..aa..aa
aa..aa..aa
aa..aa..aa
.aaaa.aaa.
..ss...s..
..........
"""),
    "quickbuds": ("mint", """
aaa....aaa
aahh..hhaa
aa.h..h.aa
aa.h..h.aa
.aa....aa.
..aa..aa..
..aa..aa..
..aa..aa..
..ss..ss..
..........
"""),
    "vicinae": ("blue", """
aaa.....hh
aaa....hhh
.aaa..hhh.
..aa..hh..
..aaahhh..
...aahh...
...aahh...
....ah....
....ss....
.....s....
"""),
    "gtk": ("amber", """
..aaaaaa..
.aaaahaaa.
aa.haa.haa
ahaaaaaaas
aaah.aaa..
aaahhaa...
.aaaahaaa.
..aaaaaaa.
...sssss..
..........
"""),
    "gestures": ("lavender", """
....aa....
.aa.aa.aa.
.aa.aa.aa.
.aa.aa.aa.
.aa.aa.aa.
aaaaaa.aaa
aaaaaaaaaa
.aaaaaaaa.
..aaaaaa..
...ssss...
"""),
    "audio": ("blue", """
....ha....
....aaa...
....a.aa..
.a..a..aa.
..a.a.aa..
...aaa....
..a.a.aa..
.a..a..aa.
....a.aa..
....aaa...
"""),
    "sourcegit": ("coral", """
..aa......
.aaha.....
..aa......
..a...aa..
..a..aaha.
..aaaaaa..
..a...a...
..a...a...
.aaha.aaha
..aa...aa.
"""),
    "cursor": ("silver", """
...aaaa...
.aaaaahah.
aaaaaaahah
a..aaaaahh
a...aaaahh
a....aaahh
a....aaahs
a..aaaahss
.aaaaaass.
...ssss...
"""),
    "vscode": ("blue", """
.......aaa
......aaaa
a...aaaaaa
aa.aaaa.ss
.aaaa..ass
.aaaa..ass
aa.aaaa.ss
a...aaaaaa
......aaaa
.......sss
"""),
    "git": ("coral", """
....aa....
...aaaa...
..aa.aaa..
.aaa..aaa.
aaaa.a.aaa
aaaaa..aaa
.aaa..aaa.
..aaaaaa..
...aaaa...
....ss....
"""),
    "zyntaxai": ("violet", """
.h.....aah
hhh...aaah
.h...aaas.
....aaas..
...aaas...
..aaas....
.aaas.....
.aas......
.as...hhh.
.....sssss
"""),
    "rex": ("amber", """
a........a
ha..aa..ah
haa.aa.aah
hhaaaahhaa
haahaaahaa
aaaa.aaaaa
aaaaaaaaaa
.aaaaaaaa.
aahaahaaha
ssssssssss
"""),
    "lunel": ("lavender", """
....aaaa..
...aaaa..h
..aaaa..hh
.aaaa....
.aaaa....h
.aaaaa....
..aaaaaa..
...aaaaaa.
....aaaa..
.....ss...
"""),
    "asus": ("coral", """
...aaaa...
..aa..aa..
.a......a.
aa..hh..aa
a...ha...a
a..aa....a
aa......aa
.aaa..aaa.
...aaaa...
....ss....
"""),
    "localsend": ("mint", """
.........h
......hhhh
...hhhhhhh
ahhhha...h
aahhaa..aa
.a...a.aa.
..a..aaa..
...aaaa...
....aa....
..........
"""),
    "macro-deck": ("violet", """
aaaaaaaaaa
a..h..h..a
a..h..h..a
ahhhhhhhha
a..a..h..a
a..a..h..a
ahhhhhhhha
a..h..h..a
a..h..h..a
ssssssssss
"""),
    "ollama": ("silver", """
aa.....aa.
aha...aha.
aha...aha.
.aa...aa..
.aaaaaaa..
.a.aaa.a..
.aaaaaaa..
.aahhhaa..
..ahhha...
...sss....
"""),
    "blur-my-shell": ("lavender", """
aaaaaaaa..
a......a..
a.aaaaaa..
a.a....a..
a.a.aaaaaa
aaa.a....a
..a.a.hh.a
..a.a.hh.a
..aaa....a
....aaaaaa
"""),
    "openbar": ("violet", """
aaaaaaaaaa
a.hh..hh.a
aaaaaaaaaa
a........a
a........a
a.a.a.a..a
a........a
a........a
a........a
ssssssssss
"""),
    "hidetopbar": ("blue", """
..hhhhhh..
..........
....aa....
...aaaa...
..aaaaaa..
.....aa...
.....aa...
aa......aa
a........a
aaaaaaaaaa
"""),
    "clipboard-indicator": ("amber", """
...hhhh...
..hh..hh..
aahhhhhhaa
aa......aa
aa.aaaa.aa
aa......aa
aa.aaaa.aa
aa......aa
aa.aaa..aa
ssssssssss
"""),
    "font-geist-nf": ("mint", """
..aaaa..h.
.aa..aa...
aa.......h
aa.......h
aa..aaa...
aa...aa...
.aa..aa...
..aaaa....
.a.a.a.a..
.sssssss..
"""),
    "font-geist": ("silver", """
..aaaaaa..
.aa....aa.
aa........
aa........
aa...aaaaa
aa......aa
.aa.....aa
..aaaaaaa.
..........
"""),
    "font-maple": ("coral", """
aa......aa
aaa....aaa
aaaa..aaaa
aa.aaaa.aa
aa..aa..aa
aa......aa
aa......aa
aa......aa
ss......ss
"""),
    "font-plex": ("blue", """
aaaaaaaa..
aa.....aa.
aa......aa
aa.....aa.
aaaaaaaa..
aa........
aa........
aa........
ss........
"""),
    "font-firacode": ("mint", """
aaaaaaaa..
aa........
aa....h...
aa.....hh.
aaaaaa...h
aa.....hh.
aa....h...
aa........
ss........
"""),
    "font-ubuntu": ("amber", """
aa......aa
aa......aa
aa......aa
aa......aa
aa......aa
aa......aa
.aa....aa.
..aaaaaa..
...ssss...
"""),
    "font-brahmi": ("lavender", """
....aa....
...a..a...
...a..a...
aaaa..aaaa
a........a
a.aaaaaa.a
a.a....a.a
a.a....a.a
s.s....s.s
"""),
    "font-hack": ("cyan", """
aa.....aa.
aa.....aa.
aa.....aa.
aa.....aa.
aaaaaaaaa.
aa.....aa.
aa.....aa.
aa.....aa.
ss.....ss.
"""),
}
