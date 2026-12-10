colors = [
    (255, 255, 255),
    (170, 170, 170),
    (85,85, 85),
    (0,0,0)
]

def decode_tile_row(low, high):
    pixels = []
    # each bit is a pixels color. bit 7 of both bytes = pixel 0 color, bit 6 of both bytes = pixel 1 color
    for x in range(8):
        low_bit = (low >> (7 - x)) & 1
        high_bit = (high >> (7 - x)) & 1  
        color = (high_bit << 1) | low_bit 
        pixels.append(color)
    return pixels

vram = bytearray(0x2000) 

def decode_tile(tile_data):
    tiles = []
    for x in range(8):
        low = tile_data[x * 2]
        high = tile_data[x * 2 + 1]
        decoded = decode_tile_row(low, high)
        tiles.append(decoded)
    return tiles