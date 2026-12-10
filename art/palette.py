"""Jewel Court palette — one source of truth for art lanes and Blender models."""

from artkit import ramp

INK = "#0b0a0c"
LACQUER = "#12171c"
LACQUER_HI = "#1c242c"
GROUT = "#3a3026"

IVORY = ramp("#e7d8b8", 5)
GOLD = ramp("#c7952f", 6)

EMERALD = ramp("#2f9e74", 6)
RUBY = ramp("#c04258", 6)
AMBER = ramp("#d99b38", 6)
LAPIS = ramp("#3f6cc4", 6)

HOUSES = [
    {"key": "emerald", "name": "Emerald", "ramp": EMERALD, "hex": "#2f9e74"},
    {"key": "ruby", "name": "Ruby", "ramp": RUBY, "hex": "#c04258"},
    {"key": "amber", "name": "Amber", "ramp": AMBER, "hex": "#d99b38"},
    {"key": "lapis", "name": "Lapis", "ramp": LAPIS, "hex": "#3f6cc4"},
]

# material ids written into the mask image (red channel)
MAT_LACQUER = 0
MAT_IVORY = 1
MAT_GOLD = 2
MAT_SOCKET = 3
MAT_GEM = 10  # + house index
