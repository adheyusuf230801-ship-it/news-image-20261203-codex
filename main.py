"""A deterministic, hand-drawn newspaper, rendered using only the standard library."""
import struct
import zlib
import math
import os
import sys

W = H = 1024
PAPER = (247, 243, 232)
INK = (19, 23, 25)
RED = (190, 41, 37)
BLUE = (31, 69, 103)
GOLD = (238, 185, 57)
GREEN = (77, 99, 65)
WHITE = (255, 253, 245)
pixels = bytearray(bytes(PAPER) * (W * H))

# Each character is five columns by seven rows, including punctuation.
FONT_DATA = {
    'A':'01110/10001/10001/11111/10001/10001/10001',
    'B':'11110/10001/10001/11110/10001/10001/11110',
    'C':'01111/10000/10000/10000/10000/10000/01111',
    'D':'11110/10001/10001/10001/10001/10001/11110',
    'E':'11111/10000/10000/11110/10000/10000/11111',
    'F':'11111/10000/10000/11110/10000/10000/10000',
    'G':'01111/10000/10000/10111/10001/10001/01111',
    'H':'10001/10001/10001/11111/10001/10001/10001',
    'I':'11111/00100/00100/00100/00100/00100/11111',
    'J':'00111/00010/00010/00010/10010/10010/01100',
    'K':'10001/10010/10100/11000/10100/10010/10001',
    'L':'10000/10000/10000/10000/10000/10000/11111',
    'M':'10001/11011/10101/10101/10001/10001/10001',
    'N':'10001/11001/10101/10011/10001/10001/10001',
    'O':'01110/10001/10001/10001/10001/10001/01110',
    'P':'11110/10001/10001/11110/10000/10000/10000',
    'Q':'01110/10001/10001/10001/10101/10010/01101',
    'R':'11110/10001/10001/11110/10100/10010/10001',
    'S':'01111/10000/10000/01110/00001/00001/11110',
    'T':'11111/00100/00100/00100/00100/00100/00100',
    'U':'10001/10001/10001/10001/10001/10001/01110',
    'V':'10001/10001/10001/10001/10001/01010/00100',
    'W':'10001/10001/10001/10101/10101/10101/01010',
    'X':'10001/10001/01010/00100/01010/10001/10001',
    'Y':'10001/10001/01010/00100/00100/00100/00100',
    'Z':'11111/00001/00010/00100/01000/10000/11111',
    '0':'01110/10001/10011/10101/11001/10001/01110',
    '1':'00100/01100/00100/00100/00100/00100/01110',
    '2':'01110/10001/00001/00010/00100/01000/11111',
    '3':'11110/00001/00001/01110/00001/00001/11110',
    '4':'00010/00110/01010/10010/11111/00010/00010',
    '5':'11111/10000/10000/11110/00001/00001/11110',
    '6':'01110/10000/10000/11110/10001/10001/01110',
    '7':'11111/00001/00010/00100/01000/01000/01000',
    '8':'01110/10001/10001/01110/10001/10001/01110',
    '9':'01110/10001/10001/01111/00001/00001/01110',
    '.':'00000/00000/00000/00000/00000/00110/00110',
    ',':'00000/00000/00000/00000/00110/00110/00100',
    ':':'00000/00110/00110/00000/00110/00110/00000',
    ';':'00000/00110/00110/00000/00110/00110/00100',
    '-':'00000/00000/00000/11111/00000/00000/00000',
    "'":'00100/00100/00010/00000/00000/00000/00000',
    '!':'00100/00100/00100/00100/00100/00000/00100',
    '?':'01110/10001/00001/00010/00100/00000/00100',
    '/':'00001/00010/00010/00100/01000/01000/10000',
    '(':'00010/00100/01000/01000/01000/00100/00010',
    ')':'01000/00100/00010/00010/00010/00100/01000',
    ' ':'00000/00000/00000/00000/00000/00000/00000',
}
FONT = {c: rows.split('/') for c, rows in FONT_DATA.items()}


def rectangle(x0, y0, x1, y1, color=INK):
    x0, y0, x1, y1 = map(int, (x0, y0, x1, y1))
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    if x1 <= x0 or y1 <= y0:
        return
    row = bytes(color) * (x1 - x0)
    for y in range(y0, y1):
        start = (y * W + x0) * 3
        pixels[start:start + len(row)] = row


def circle(cx, cy, radius, color=INK):
    for y in range(int(cy - radius), int(cy + radius) + 1):
        half = int(math.sqrt(max(0, radius * radius - (y - cy) ** 2)))
        rectangle(cx - half, y, cx + half + 1, y + 1, color)


def line(x0, y0, x1, y1, color=INK, width=2):
    steps = max(abs(int(x1 - x0)), abs(int(y1 - y0)), 1)
    for i in range(steps + 1):
        x = round(x0 + (x1 - x0) * i / steps)
        y = round(y0 + (y1 - y0) * i / steps)
        rectangle(x - width // 2, y - width // 2,
                  x - width // 2 + width, y - width // 2 + width, color)


def polygon(points, color=INK):
    for y in range(math.ceil(min(p[1] for p in points)),
                   math.ceil(max(p[1] for p in points))):
        crossings = []
        for a, b in zip(points, points[1:] + points[:1]):
            if min(a[1], b[1]) <= y + 0.5 < max(a[1], b[1]):
                crossings.append(a[0] + (y + 0.5 - a[1]) *
                                 (b[0] - a[0]) / (b[1] - a[1]))
        crossings.sort()
        for i in range(0, len(crossings), 2):
            rectangle(math.ceil(crossings[i]), y,
                      math.ceil(crossings[i + 1]), y + 1, color)


def triangle(a, b, c, color=INK):
    polygon([a, b, c], color)


def star(cx, cy, radius, color, tips=5, inner=0.4):
    points = []
    for i in range(tips * 2):
        angle = -math.pi / 2 + i * math.pi / tips
        r = radius if i % 2 == 0 else radius * inner
        points.append((cx + math.cos(angle) * r, cy + math.sin(angle) * r))
    polygon(points, color)


def measure(text, scale, gap=None):
    gap = scale if gap is None else gap
    return len(text) * (5 * scale + gap) - gap if text else 0


def text(label, x, y, scale, color=INK, gap=None, limit=None):
    gap = scale if gap is None else gap
    assert label == label.upper() and label.isascii()
    assert x >= 0 and y >= 0 and y + 7 * scale <= H
    assert x + measure(label, scale, gap) <= (W if limit is None else limit), label
    for char in label:
        for row, bits in enumerate(FONT[char]):
            for col, bit in enumerate(bits):
                if bit == '1':
                    rectangle(x + col * scale, y + row * scale,
                              x + (col + 1) * scale, y + (row + 1) * scale, color)
        x += 5 * scale + gap


def lines(labels, x, y, scale, step, limit, gap=None):
    for i, label in enumerate(labels):
        text(label, x, y + step * i, scale, gap=gap, limit=limit)


def centered(label, y, scale):
    text(label, (W - measure(label, scale)) // 2, y, scale)


def panel(x0, y0, x1, y1):
    rectangle(x0, y0, x1, y0 + 3)
    rectangle(x0, y1 - 1, x1, y1)


def skyline(x, baseline, widths, heights, color=INK):
    for width, height in zip(widths, heights):
        rectangle(x, baseline - height, x + width, baseline, color)
        x += width + 5


# Masthead: generous white space makes the date an unmistakable second line.
rectangle(32, 16, 992, 19)
centered('THE WORLD', 33, 6)
centered('THURSDAY 3 DECEMBER 2026', 99, 4)
rectangle(32, 143, 992, 145)

panel(32, 170, 992, 430)
lines(['XI WELCOMES KIM', 'TO BEIJING'], 46, 191, 4, 38, 620)
lines(['CHINA AND NORTH KOREA PLEDGE CLOSER TIES',
       "ON KIM'S FIRST STATE VISIT"], 46, 291, 2, 22, 620)
text('FIRST STATE VISIT BY KIM; XI VOWS STRONGER ECONOMIC TIES',
     46, 335, 2, gap=0, limit=620)
# The deck ends at y=349; leave 15 px clear before the red rule.
rectangle(46, 364, 115, 370, RED)
text('DIPLOMACY / BEIJING', 46, 393, 2, limit=620)
line(639, 191, 639, 409, width=1)
# Flagpoles and national flags.
line(669, 204, 669, 371, width=3)
line(833, 204, 833, 371, width=3)
rectangle(671, 206, 815, 296, RED)
star(695, 231, 14, GOLD)
for sx, sy in [(716, 216), (726, 230), (726, 246), (715, 259)]:
    star(sx, sy, 5, GOLD)
rectangle(835, 206, 979, 296, BLUE)
rectangle(835, 221, 979, 281, WHITE)
rectangle(835, 226, 979, 276, RED)
circle(869, 251, 20, WHITE)
star(869, 251, 18, RED)
skyline(660, 410, [28, 22, 37, 45, 28, 39, 39, 20],
         [38, 66, 45, 64, 86, 43, 61, 35])
triangle((788, 346), (819, 329), (850, 346))
rectangle(660, 410, 980, 414)

panel(32, 450, 500, 690)
panel(524, 450, 992, 690)
lines(['KYIV UNDER FIRE'], 44, 467, 3, 27, 488, gap=1)
lines(['RUSSIAN STRIKES DAMAGE BRITISH',
       "ENVOY'S RESIDENCE AND GERMAN EMBASSY,",
       '24 KILLED ACROSS UKRAINE'], 44, 530, 2, 20, 488)
skyline(52, 677, [43, 34, 48, 34, 50, 37, 46, 48],
         [29, 46, 33, 55, 36, 45, 28, 42])
star(164, 629, 27, GOLD, tips=9)
star(164, 629, 17, RED, tips=8)
star(343, 626, 24, GOLD, tips=9)
star(343, 626, 14, RED, tips=8)
rectangle(48, 677, 482, 680)

lines(['UN: WAR CRIMES', 'GROUNDS IN LEBANON'], 536, 467, 3, 27, 980, gap=1)
lines(['UN INQUIRY FINDS REASONABLE GROUNDS',
       'ISRAEL MAY HAVE COMMITTED WAR CRIMES',
       'IN LEBANON'], 536, 530, 2, 20, 980)
# Symmetric justice scales and olive sprigs.
line(758, 609, 758, 670, width=4)
circle(758, 609, 5)
line(689, 621, 827, 621, width=3)
triangle((741, 675), (758, 662), (775, 675))
for cx in (698, 818):
    line(cx, 621, cx - 18, 651, width=1)
    line(cx, 621, cx + 18, 651, width=1)
    polygon([(cx - 23, 651), (cx + 23, 651),
             (cx + 14, 662), (cx - 14, 662)])
for sign in (-1, 1):
    line(758 + sign * 104, 676, 758 + sign * 136, 615, GREEN, 2)
    for i in range(4):
        cx, cy = 758 + sign * (110 + i * 7), 663 - i * 12
        polygon([(cx, cy + 6), (cx - 12, cy - 4), (cx - 11, cy - 11), (cx, cy - 3)], GREEN)
        polygon([(cx, cy + 3), (cx + 12, cy - 4), (cx + 13, cy - 12), (cx + 2, cy - 4)], GREEN)

for left, right in [(32, 344), (356, 668), (680, 992)]:
    panel(left, 710, right, 940)

lines(['ESTONIA SHUTS', 'BORDER WITH RUSSIA'], 44, 725, 3, 27, 332, gap=0)
lines(['BORDER CLOSED', 'INDEFINITELY OVER', 'SABOTAGE AND ARSON PLOTS'],
      44, 790, 2, 20, 332)
# Fence mesh, posts, and a striped closed barrier.
for x in range(52, 321, 17):
    line(x, 871, min(x + 38, 326), 920, BLUE, 1)
    line(x, 920, min(x + 38, 326), 871, BLUE, 1)
for x in (52, 121, 190, 259, 326):
    rectangle(x, 862, x + 3, 927)
rectangle(57, 883, 321, 895, WHITE)
for x in range(60, 315, 26):
    polygon([(x, 883), (x + 12, 883), (x + 5, 895), (x - 7, 895)], RED)
rectangle(57, 883, 65, 927)

lines(['50 MIGRANTS DEAD', 'OFF MAURITANIA'], 368, 725, 3, 27, 656, gap=0)
lines(['BOAT CAPSIZES OFF THE', 'COAST; DOZENS MISSING'],
      368, 790, 2, 20, 656)
polygon([(465, 870), (558, 870), (544, 894), (482, 894)])
line(510, 848, 510, 869, width=3)
triangle((514, 849), (514, 866), (540, 866), RED)
for y in (903, 918):
    for x in range(378, 644, 38):
        line(x, y, x + 9, y + 4, BLUE, 2)
        line(x + 9, y + 4, x + 23, y - 3, BLUE, 2)
        line(x + 23, y - 3, x + 37, y, BLUE, 2)

lines(['STORM BATTERS', 'SOUTHERN CALIFORNIA'], 692, 725, 3, 27, 980, gap=0)
lines(['HEAVY RAIN AND FLASH', 'FLOODS; ONE PRESUMED DEAD',
       'NEAR LOS ANGELES'], 692, 790, 2, 20, 980, gap=0)
circle(798, 887, 17)
circle(825, 878, 25)
circle(856, 886, 20)
rectangle(786, 887, 875, 901)
for x in (787, 805, 860, 878):
    line(x, 910, x - 9, 931, BLUE, 3)
polygon([(837, 897), (821, 917), (834, 917), (826, 939),
         (851, 911), (837, 911), (848, 897)], GOLD)

rectangle(32, 950, 992, 953)
footer_lines = [
    ['BUFFETT, 96, DIES - TRIBUTES TO THE ORACLE OF OMAHA',
     'GUKESH DRAWS GAME 7, STILL TRAILS SINDAROV',
     'NASA GROWS STRAWBERRIES IN SPACE-LIKE CHAMBERS'],
    ["EPSTEIN FILES BILL HEADS TO TRUMP'S DESK",
     'UN CHIEF RACE DEADLOCKED AS ESPINOSA WITHDRAWS',
     'CHINA TESTS SPACE WEAPON, PENTAGON SAYS'],
]
footer_bottom = 953
for y, footer in zip((966, 988), footer_lines):
    total = sum(measure(item, 1) for item in footer) + 14 * (len(footer) - 1)
    assert total <= 960
    cursor = (W - total) // 2
    assert 32 <= cursor and cursor + total <= 992
    assert footer_bottom < y and y + 7 <= H
    footer_bottom = y + 7
    for i, item in enumerate(footer):
        text(item, cursor, y, 1, limit=992)
        cursor += measure(item, 1)
        if i < len(footer) - 1:
            circle(cursor + 7, y + 3, 1)
            cursor += 14


def chunk(kind, payload):
    return (struct.pack('>I', len(payload)) + kind + payload +
            struct.pack('>I', zlib.crc32(kind + payload) & 0xffffffff))


def main():
    raw = b''.join(b'\x00' + pixels[y * W * 3:(y + 1) * W * 3] for y in range(H))
    png = (b'\x89PNG\r\n\x1a\n' +
           chunk(b'IHDR', struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0)) +
           chunk(b'IDAT', zlib.compress(raw, 6)) + chunk(b'IEND', b''))
    output = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    os.makedirs(output, exist_ok=True)
    with open(output + '/entry.png', 'wb') as target:
        target.write(png)


if __name__ == '__main__':
    main()
