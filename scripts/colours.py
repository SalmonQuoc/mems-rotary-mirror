"""One colour per layer, used in every figure and in the 3D model."""

LAYER = dict(
    Si='#c9ccd1',
    nitride='#b9a9d1',
    poly0='#e58a2e',
    ox1='#e3f2fb',
    poly1='#45a89a',
    ox2='#b9dcf2',
    poly2='#3b5fa6',
    metal='#f2c414',
)
OPEN = '#d81b60'  # openings etched into an oxide
HOT, COLD, CURRENT = '#d7301f', '#5a9bd4', '#d7301f'


def tint(c, a=0.35):
    """mix with white; a = 1 keeps the colour"""
    v = [int(c[i : i + 2], 16) for i in (1, 3, 5)]
    return '#' + ''.join(f'{round(255+(x-255)*a):02x}' for x in v)
