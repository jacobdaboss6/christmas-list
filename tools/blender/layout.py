"""Where everything goes. Blender coordinates: +X right, +Y away from the lake, +Z up, in metres."""

F = 0.30            # cabin floor
ISLAND = F + 0.92
COFFEE = F + 0.90
TEA = F + 0.34
VANITY = F + 0.86
DESK = F + 0.74
BENCH = 0.12 + 0.92

# slug: (x, y, z, turn in degrees, place)
ITEMS = {
    "rosle-16024": (-3.28, 5.38, ISLAND, 12, "kitchen"),
    "rsvp-punch5": (-2.88, 5.40, ISLAND, 8, "kitchen"),
    "sori-yanagi-bowl-strainer": (-2.53, 5.34, ISLAND, 0, "kitchen"),
    "plusroc": (-2.14, 5.34, ISLAND, 10, "kitchen"),
    "jbprince-kunz": (-3.24, 4.97, ISLAND, 12, "kitchen"),
    "loeff-lee-kunz": (-2.84, 4.97, ISLAND, 28, "kitchen"),
    "firecracker-double-barrel": (-2.54, 5.02, ISLAND, 24, "kitchen"),
    "apron": (-1.84, 5.885, 1.14, 10, "kitchen"),
    "groundd": (-4.66, 1.72, COFFEE, 58, "coffee"),
    "orange-sunset": (-4.72, 2.04, COFFEE, 48, "coffee"),
    "bottlecup": (-4.64, 2.34, COFFEE, 46, "coffee"),
    "mcdonalds-koi-tea-set": (-2.66, 1.70, TEA, 30, "tea"),
    "braun-9677cc": (-0.02, 7.08, VANITY, 14, "grooming"),
    "laifen-t1-pro": (0.31, 7.05, VANITY, 18, "grooming"),
    "samsung-p7-1tb": (3.05, 6.93, DESK, 16, "tech"),
    "cocksedge-shade-mini": (3.45, 2.25, 1.85, 0, "home"),
    "amazon-gift-card": (1.02, 2.22, F + 0.165, 26, "tree"),
    "hozo": (-2.70, 13.48, BENCH, 8, "tools"),
    "neoruler": (-2.33, 13.57, BENCH, 4, "tools"),
    "neocaliper": (-2.06, 13.43, BENCH, 6, "tools"),
    "craighill-metrolog-ruler": (-1.76, 13.40, BENCH, 6, "tools"),
    "magnetic-bit-sleeve": (-1.88, 13.60, BENCH, 10, "tools"),
    "klein-knect-essential": (-1.50, 13.64, BENCH, 12, "tools"),
    "neosander": (-4.33, 13.42, BENCH, 10, "printing"),
    "wen-6307": (-4.02, 13.72, BENCH, 4, "printing"),
    "fanttik-f2-pro": (-3.42, 13.64, BENCH, 14, "printing"),
    "happy-caveman-campfire": (-3.70, -3.10, 0.0, 0, "outdoors"),
    "weathertech-sunshade": (3.40, 10.20, 0.08, 0, "car"),
}

# place: (label, list category, target, azimuth from the front toward +X, elevation, width to fit in metres)
PLACES = {
    "kitchen": ("Kitchen", "Kitchen", (-2.30, 5.20, 1.32), 20, 36, 2.50),
    "tea": ("Tea", "Tea", (-2.62, 1.74, 0.74), 30, 34, 0.98),
    "coffee": ("Coffee", "Coffee", (-4.64, 2.04, 1.32), 56, 18, 1.10),
    "tools": ("Tools", "Tools", (-1.90, 13.50, 1.10), 14, 46, 1.85),
    "printing": ("3D printing", "3D printing", (-4.05, 13.60, 1.14), 18, 36, 1.75),
    "grooming": ("Grooming", "Grooming", (0.14, 7.06, 1.24), 14, 18, 0.74),
    "outdoors": ("Outdoors", "Outdoors", (-3.70, -2.95, 0.52), 24, 17, 2.90),
    "fishing": ("Fishing", "Fishing", (2.55, -9.10, 0.45), 34, 25, 3.00),
    "car": ("Car", "Car", (3.50, 12.10, 1.02), 36, 16, 4.00),
    "tech": ("Tech", "Tech", (2.86, 7.02, 1.16), 20, 30, 1.25),
    "home": ("Home", "Home", (3.35, 2.50, 1.42), 26, 8, 2.00),
    "books": ("Books", "Books", (4.30, 7.20, 1.73), 12, 10, 1.00),
    "tree": ("Under the tree", "Other", (0.94, 2.30, 0.50), 24, 24, 0.78),
}

# Where each place's label sits on the map.
ANCHORS = {
    "kitchen": (-2.75, 5.15, 1.75), "tea": (-2.6, 1.7, 1.05), "coffee": (-4.65, 2.0, 1.75),
    "tools": (-1.9, 13.6, 1.75), "printing": (-4.5, 13.6, 1.85), "grooming": (0.35, 7.1, 1.9),
    "outdoors": (-3.7, -3.1, 1.15), "fishing": (2.5, -8.9, 0.95), "car": (3.4, 12.4, 2.25),
    "tech": (2.7, 7.0, 1.75), "home": (3.45, 2.25, 2.35), "books": (4.35, 7.2, 2.5), "tree": (0.3, 3.0, 2.2),
}

# Interest props: id -> (place, point to look at, width to fit)
INTERESTS = {
    "jesses-teahouse": ("tea", (-2.22, 1.98, 0.70), 0.50),
    "gongfu-tea-ware": ("tea", (-2.98, 1.50, 0.69), 0.50),
    "hot-sauce-peppers": ("kitchen", (-2.24, 4.94, 1.29), 0.50),
    "cooking": ("kitchen", (-3.02, 7.05, 1.32), 1.30),
    "bambu-filament": ("printing", (-4.20, 13.88, 1.70), 1.15),
    "fishing": ("fishing", (2.45, -9.40, 0.50), 2.00),
    "home-assistant-maker": ("tech", (3.28, 7.12, 1.10), 0.45),
    "books-audiobooks": ("books", (4.10, 7.20, 1.75), 0.55),
    "knives": ("tools", (-1.04, 13.45, 1.09), 0.42),
}

# Lanterns that mark the paths: (x, y)
LANTERNS = [(-.1, -1.15), (1.75, -1.15), (.15, -2.25), (2.05, -2.2), (.65, -3.3), (2.65, -3.25), (1.15, -4.35),
            (3.25, -4.3), (-1.1, -2.45), (-1.75, -3.6), (-2.2, -4.6), (-5.6, -3.9), (-5.5, -2.0), (5.9, .6), (6.0, 2.4),
            (6.0, 4.3), (6.0, 6.2), (5.9, 8.2), (.5, 9.2), (-1.3, 9.5), (-3.2, 9.6), (-5.2, 9.6), (.7, 11.4), (.7, 13.4)]

# Where framed photos stand for new gifts that have no 3D model yet.
# place: (photo height, direction it faces, spots as (x, y, z)). Every spot is on a real surface and clear
# of the gifts. If a place runs out of spots, extra gifts still appear in its row and on their cards.
PRINTS = {
    "kitchen": (.17, 16, [(-3.64, 5.50, ISLAND), (-3.64, 5.20, ISLAND), (-3.64, 4.84, ISLAND)]),
    "coffee": (.13, 52, [(-4.60, 2.93, COFFEE), (-4.46, 2.55, COFFEE)]),
    "tea": (.13, 30, [(-2.10, 1.56, TEA), (-2.30, 1.41, TEA), (-3.08, 2.03, TEA)]),
    "tools": (.17, 10, [(-2.98, 13.80, BENCH), (-2.99, 13.40, BENCH), (-1.22, 13.84, BENCH)]),
    "printing": (.15, 14, [(-3.74, 13.36, BENCH), (-4.08, 13.34, BENCH), (-3.14, 13.82, BENCH)]),
    "grooming": (.13, 14, [(.56, 7.10, VANITY), (-.29, 7.12, VANITY), (1.10, 6.92, VANITY)]),
    "tech": (.15, 18, [(3.00, 7.24, DESK), (2.06, 7.12, DESK), (2.06, 6.85, DESK)]),
    "home": (.13, 24, [(3.55, 2.36, F + .495), (3.365, 2.375, F + .495)]),
    "books": (.15, 8, [(4.26, 7.17, F + 1.334), (4.44, 7.17, F + 1.334)]),
    "tree": (.17, 24, [(1.27, 2.56, F), (.73, 1.90, F), (1.22, 2.02, F)]),
    "car": (.42, 36, [(4.98, 11.40, .08), (4.82, 10.15, .08), (4.98, 12.50, .08)]),
    "outdoors": (.30, 24, [(-3.02, -2.80, .0), (-2.60, -2.86, .0), (-5.05, -2.95, .0)]),
    "fishing": (.24, 34, [(2.60, -9.60, .24), (2.26, -9.86, .24), (2.74, -8.30, .24)]),
}
