# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can players take and peel five stamps by hand?
# Date: 2026-12-28


def build(shape, label):
    """Place the static sorting room in centimetres around the empty worktop."""
    plaster, teal, walnut, brass = "#EBD8AD", "#256864", "#754128", "#E4AC4C"
    paper, glass, red = "#F6E6C9", "#8ECCDB", "#B74333"

    def shade(color, amount):
        return "#" + "".join(f"{min(255, round(int(color[i:i+2], 16) * amount)):02x}"
                             for i in (1, 3, 5))

    oak, trim, shadow = shade(walnut, 1.38), shade(walnut, .72), shade(walnut, .48)
    mint, enamel = shade(teal, 1.41), shade(teal, .68)
    kraft, linen = shade(plaster, .79), shade(paper, .89)
    serial = 0

    def part(name, x, y, z, depth, width, height, color, yaw=0, solid=False, kind="box"):
        nonlocal serial
        serial += 1
        shape(f"{name}_{serial:03}", kind, (x, y, z), (depth, width, height), color,
              yaw=yaw, solid=solid)

    # Wall coordinates run along the plaster, with the trim projecting inwards.
    part("Floor", -65, 0, -6, 620, 700, 12, oak, solid=True)
    part("Ceiling", -65, 0, 346, 620, 700, 12, paper, solid=True)
    for x, y, length, direction, angle in ((235, 0, 680, -1, 0), (-365, 0, 680, 1, 0),
                                          (-65, -340, 600, 1, 90), (-65, 340, 600, -1, 90)):
        def wall(name, inset, along, z, depth, width, height, color, solid=False):
            u, v = (along, inset * direction) if angle else (inset * direction, along)
            part(name, x + u, y + v, z, depth, width, height, color, angle, solid)

        wall("Plaster", -5, 0, 170, 10, length, 340, plaster, True)
        wall("Panel", 1, 0, 50, 2, length, 100, teal)
        for i in range(1, 10):
            wall("Stile", 3, length * (i / 10 - .5), 53, 2, 5, 86, mint)
        wall("Skirt", 3, 0, 5, 6, length - 12 if angle else length, 10, trim)
        wall("Rail", 3, 0, 99, 6, length - 12 if angle else length, 6, walnut)
        wall("Inlay", 6.5, 0, 100, 1, length - 12, 1, brass)
        wall("Cornice", 4, 0, 334, 8, length - 16 if angle else length, 12, walnut)
    for y in range(-300, 301, 40):
        part("BoardJoint", -65, y, .05, 588, .42, .1, trim)
    for x in (-265, -65, 135):
        part("Joist", x, 0, 332, 13, 664, 16, trim)

    # Six-pane sash, painted street silhouettes behind the glazing bars.
    part("Sky", -65, -339, 202, 264, 2, 184, glass)
    for i, h in enumerate((32, 41, 26, 20, 49, 39, 34, 28)):
        x = -180.5 + i * 33
        part("Roof", x, -337.5, 110 + h / 2, 33, 1, h, mint)
        part("Chimney", x + 8, -337.5, 115 + h, 5, 1, 10, mint)
    for x in (-200, -109, -21, 70):
        part("Sash", x, -333, 202, 6, 8, 184, paper)
    for z in (107, 208, 297):
        part("SashRail", -65, -332, z, 276, 11, 6, paper)
    part("Sill", -65, -326, 105, 288, 26, 6, oak)
    part("Valance", -65, -326, 299, 288, 19, 10, trim)

    # A continuous, collision-enabled work surface with the brass below its lip.
    part("Tabletop", 0, 0, 83, 90, 204, 6, walnut, solid=True)
    part("DeskBand", 0, 0, 79, 88, 202, 2, brass)
    part("Apron", 0, 0, 71, 84, 196, 14, trim)
    for y in (-64, 0, 64):
        part("Drawer", -43, y, 71, 2, 60, 12, oak)
        part("Pull", -45.5, y, 71, 3, 12, 3, brass)
    for x in (-36, 36):
        for y in (-91, 91):
            part("Leg", x, y, 36, 10, 10, 56, walnut, solid=True)
            part("Foot", x, y, 4, 11, 11, 8, brass)

    # Sorting bank. Each occupied cell contains an uneven bundle and a loose letter.
    part("Plinth", 190, 0, 44, 70, 294, 88, trim, solid=True)
    part("Counter", 187, 0, 91, 78, 302, 6, oak, solid=True)
    part("Back", 223, 0, 154, 6, 284, 120, shadow)
    for i in range(8):
        part("Divider", 199, i * 40 - 140, 154, 42, 4, 120, walnut)
    for row in range(5):
        part("Shelf", 198, 0, 96 + row * 29, 46, 286, 4, oak)
    part("Crown", 198, 0, 217, 52, 294, 6, trim)
    part("Fillet", 171, 0, 216, 2, 290, 2, brass)
    for col in range(7):
        y = (col - 3) * 40
        part("Cupboard", 153, y, 44, 4, 38, 74, walnut)
        part("Inset", 150, y, 44, 2, 29, 63, oak)
        part("Knob", 147, y, 67, 5, 5, 5, brass, kind="sphere")
        part("Index", 174, y, 96, 2, 17, 5, brass)
        for row in range(4):
            if 2 <= col <= 4 and row in (1, 2):
                continue  # The centre sign spans these six bays.
            n = 7 * row + col
            if n in (3, 7, 19, 25):
                continue
            h, z = 5 + (n * 7) % 15, 98 + 29 * row
            x = 191 + (n * 11) % 12
            part("Bundle", x, y, z + h / 2, 24, 29, h, (linen, kraft, paper)[n % 3], n % 9 - 4)
            part("Letter", x - 2, y + n % 3 - 1, z + h + .5, 23, 29, 1, paper, n % 13 - 6)
            if n % 2:
                part("Tie", x - 2, y, z + h + 1.25, 21, 2, .5, red)
    part("SignRim", 173, 0, 154, 4, 120, 54, brass)
    part("Enamel", 170, 0, 154, 2, 116, 50, enamel)
    label("PostOffice", "POSTA", (168, 0, 162), 18, paper)
    label("Branch", "ANKARA", (168, 0, 141), 7, brass)
    for y in (-40, 40):
        part("SignRule", 168.5, y, 141, 1, 22, 1, brass)
        part("Stud", 168, y * 1.35, 162, 3, 3, 3, brass, kind="sphere")

    # Dispatch door to the right, tear-off calendar and parcels to the left.
    part("Casing", 226, 237, 120, 6, 134, 240, trim)
    part("Door", 222, 237, 114, 4, 116, 228, teal)
    part("DoorGlass", 219, 237, 168, 2, 92, 92, glass)
    for y in (213, 237, 261):
        part("Bar", 217, y, 168, 2, 3, 92, mint)
    part("LetterPlate", 218, 237, 99, 4, 55, 14, brass)
    part("Slot", 215, 237, 99, 2, 43, 5, shadow)
    part("Handle", 216, 189, 100, 9, 7, 7, brass, kind="sphere")
    part("Calendar", 232, -232, 186, 6, 67, 86, walnut)
    part("Leaves", 228, -232, 183, 2, 59, 72, paper)
    part("MonthBand", 226, -232, 210, 2, 59, 18, red)
    label("Month", "MAYIS", (224, -232, 210), 9, paper)
    label("Day", "19", (226, -232, 180), 23, trim)
    label("Year", "1938", (226, -232, 156), 6, teal)
    part("ParcelBench", 191, -232, 32, 61, 132, 64, teal, solid=True)
    part("BenchTop", 191, -232, 67, 67, 140, 6, walnut)
    for y, z, w, h in ((-262, 70, 58, 26), (-262, 96, 45, 19), (-199, 70, 51, 39)):
        part("Parcel", 190, y, z + h / 2, 43, w, h, kraft)
        part("Cord", 190, y, z + h / 2, 44, 2, h + 1, linen)
        part("String", 190, y, z + h / 2, 44.5, w + 1, 2, linen)
        part("Tag", 167.75, y + 11, z + h * .76, 1, 12, 6, paper)

    # Ledgers on the sideboard. Their spines face the centre aisle.
    part("Sideboard", -65, 299, 47, 196, 60, 94, walnut, solid=True)
    part("Ledge", -65, 299, 97, 204, 66, 6, oak)
    for i, h in enumerate((36, 39, 42, 35, 35, 38, 44, 42)):
        x = i * 9 - 143
        part("Ledger", x, 289, 100 + h / 2, 8, 29, h, (teal, trim, red, trim)[i % 4])
        part("Gilt", x, 274, 91 + h, 7, 1, 2, brass)
    for i in range(5):
        part("Mail", -20, 296, 105 + 10 * i, 49, 35, 10, (linen, paper)[i % 2], 3 * i - 6)
