
import unittest

from graphics import Graphics


class TestMemory:
    def __init__(self):
        self.data = [0] * 0x10000
        self.io = [0] * 0x80
        self.vram_banks = [bytearray(0x2000), bytearray(0x2000)]
        self.oam = bytearray(0xA0)
        self.bg_palette_ram = bytearray(64)
        self.obj_palette_ram = bytearray(64)
        self.graphics = None

    def read(self, address):
        if 0xFF00 <= address <= 0xFF7F:
            return self.io[address - 0xFF00]
        if address == 0xFFFF:
            return self.data[address]
        return self.data[address]

    def write(self, address, value):
        value &= 0xFF
        if 0xFF00 <= address <= 0xFF7F:
            self.io[address - 0xFF00] = value
        else:
            self.data[address] = value

    def read_vram(self, address, bank=0):
        return self.vram_banks[bank][address - 0x8000]

    def write_vram(self, address, value, bank=0):
        self.vram_banks[bank][address - 0x8000] = value & 0xFF

    def read_oam(self, address):
        return self.oam[address - 0xFE00]

    def write_oam(self, address, value):
        self.oam[address - 0xFE00] = value & 0xFF


class TestSurface:
    def __init__(self):
        self.pixels = [[(0, 0, 0) for _ in range(160)] for _ in range(144)]

    def set_at(self, position, color):
        x, y = position
        self.pixels[y][x] = color

    def get_at(self, position):
        x, y = position
        return self.pixels[y][x]

    def fill(self, color):
        self.pixels = [[color for _ in range(160)] for _ in range(144)]


class GraphicsTests(unittest.TestCase):
    def setUp(self):
        self.memory = TestMemory()
        self.graphics = Graphics(self.memory)
        self.surface = TestSurface()

        self.memory.write(0xFF40, 0x93)

        for palette in (self.memory.bg_palette_ram, self.memory.obj_palette_ram):
            self.set_palette(palette, 0, 0, 0x7FFF)
            self.set_palette(palette, 0, 1, 0x001F)
            self.set_palette(palette, 0, 2, 0x03E0)
            self.set_palette(palette, 0, 3, 0x7C00)

    def set_palette(self, palette, number, color_id, color):
        index = number * 8 + color_id * 2
        palette[index] = color & 0xFF
        palette[index + 1] = (color >> 8) & 0xFF

    def write_tile(self, tile_id, color_id, bank=0):
        address = 0x8000 + tile_id * 16

        for row in range(8):
            low = 0xFF if color_id & 1 else 0
            high = 0xFF if color_id & 2 else 0

            self.memory.write_vram(address + row * 2, low, bank)
            self.memory.write_vram(address + row * 2 + 1, high, bank)

    def write_tile_row(self, tile_id, row, colors, bank=0):
        address = 0x8000 + tile_id * 16 + row * 2
        low = 0
        high = 0

        for x, color in enumerate(colors):
            low |= (color & 1) << (7 - x)
            high |= ((color >> 1) & 1) << (7 - x)

        self.memory.write_vram(address, low, bank)
        self.memory.write_vram(address + 1, high, bank)

    def write_map_tile(self, tile_id, x=0, y=0, attributes=0):
        address = 0x9800 + y * 32 + x
        self.memory.write_vram(address, tile_id, 0)
        self.memory.write_vram(address, attributes, 1)

    def write_sprite(self, index, y, x, tile_id, attributes=0):
        address = 0xFE00 + index * 4
        self.memory.write_oam(address, y)
        self.memory.write_oam(address + 1, x)
        self.memory.write_oam(address + 2, tile_id)
        self.memory.write_oam(address + 3, attributes)

    def test_initial_state(self):
        self.assertEqual(self.graphics.LY, 0)
        self.assertEqual(self.graphics.mode, 2)
        self.assertEqual(len(self.graphics.framebuffer), 144)
        self.assertEqual(len(self.graphics.framebuffer[0]), 160)

    def test_tile_decoding(self):
        decoded = self.graphics.decode_tile_row(0x80, 0x40)
        self.assertEqual(decoded, [1, 2, 0, 0, 0, 0, 0, 0])

    def test_tile_attributes(self):
        result = self.graphics.decode_tile_attributes(0xE9)
        self.assertEqual(result, (1, 1, True, True, True))

    def test_background_full_screen(self):
        self.write_tile(1, 1)
        self.write_map_tile(1)
        self.write_map_tile(1, 19, 17)

        self.graphics.draw_background(self.surface)

        expected = self.graphics.get_background_color(1, 0)
        self.assertEqual(self.graphics.framebuffer[0][0], 1)
        self.assertEqual(self.surface.get_at((0, 0)), expected)
        self.assertEqual(self.graphics.framebuffer[143][159], 1)

    def test_background_single_scanline(self):
        self.write_tile(1, 1)
        self.write_map_tile(1, 0, 6)

        self.graphics.framebuffer[49] = [3] * 160
        self.graphics.framebuffer[50] = [0] * 160
        self.graphics.framebuffer[51] = [3] * 160

        self.graphics.draw_background(self.surface, 50, 51)

        self.assertEqual(self.graphics.framebuffer[49][0], 3)
        self.assertEqual(self.graphics.framebuffer[50][0], 1)
        self.assertEqual(self.graphics.framebuffer[51][0], 3)

    def test_background_x_flip(self):
        self.write_tile_row(1, 0, [1, 2, 0, 0, 0, 0, 0, 0])
        self.write_map_tile(1, attributes=0x20)

        self.graphics.draw_background(self.surface, 0, 1)

        self.assertEqual(self.graphics.framebuffer[0][0], 0)
        self.assertEqual(self.graphics.framebuffer[0][6], 2)
        self.assertEqual(self.graphics.framebuffer[0][7], 1)

    def test_background_second_vram_bank(self):
        self.write_tile(1, 1, bank=0)
        self.write_tile(1, 2, bank=1)
        self.write_map_tile(1, attributes=0x08)

        self.graphics.draw_background(self.surface, 0, 1)

        self.assertEqual(self.graphics.framebuffer[0][0], 2)

    def test_window_position(self):
        self.write_tile(2, 2)
        self.memory.write(0xFF40, 0xB3)
        self.memory.write(0xFF4A, 2)
        self.memory.write(0xFF4B, 7)
        self.memory.write_vram(0x9800, 2, 0)

        self.graphics.draw_background(self.surface)
        self.graphics.draw_window(self.surface, 2, 3)

        self.assertEqual(self.graphics.framebuffer[2][0], 2)
        self.assertEqual(self.graphics.framebuffer[1][0], 2)

    def test_window_left_clipping(self):
        self.write_tile(2, 2)
        self.memory.write(0xFF40, 0xB3)
        self.memory.write(0xFF4A, 0)
        self.memory.write(0xFF4B, 0)
        self.memory.write_vram(0x9800, 2, 0)

        self.graphics.draw_window(self.surface, 0, 1)

        self.assertEqual(self.graphics.framebuffer[0][0], 2)

    def test_window_outside_screen(self):
        self.memory.write(0xFF40, 0xB3)
        self.memory.write(0xFF4B, 167)

        self.graphics.draw_window(self.surface)

        self.assertEqual(self.graphics.framebuffer[0][0], 0)

    def test_sprite_rendering(self):
        self.write_tile(3, 1)
        self.write_sprite(0, 16, 8, 3)

        self.graphics.draw_background(self.surface)
        self.graphics.draw_sprites(self.surface)

        expected = self.graphics.get_sprite_color(1, 0)
        self.assertEqual(self.surface.get_at((0, 0)), expected)

    def test_sprite_transparency(self):
        self.write_tile(3, 0)
        self.write_sprite(0, 16, 8, 3)

        self.graphics.draw_background(self.surface)
        self.graphics.draw_sprites(self.surface)

        self.assertEqual(self.graphics.framebuffer[0][0], 0)
        self.assertEqual(self.surface.get_at((0, 0)), (255, 255, 255))

    def test_sprite_oam_priority(self):
        self.write_tile(3, 1)
        self.write_tile(4, 2)
        self.write_sprite(0, 16, 8, 3)
        self.write_sprite(1, 16, 8, 4)

        self.graphics.draw_background(self.surface)
        self.graphics.draw_sprites(self.surface)

        expected = self.graphics.get_sprite_color(1, 0)
        self.assertEqual(self.surface.get_at((0, 0)), expected)

    def test_sprite_background_priority(self):
        self.write_tile(1, 1)
        self.write_tile(3, 2)
        self.write_map_tile(1, attributes=0x80)
        self.write_sprite(0, 16, 8, 3)

        self.graphics.draw_background(self.surface)
        self.graphics.draw_sprites(self.surface)

        expected = self.graphics.get_background_color(1, 0)
        self.assertEqual(self.surface.get_at((0, 0)), expected)

    def test_first_ten_sprites_limit(self):
        self.write_tile(3, 1)
        self.write_tile(4, 2)

        for index in range(10):
            self.write_sprite(index, 16, 8, 3)

        self.write_sprite(10, 16, 8, 4)

        self.graphics.draw_background(self.surface)
        self.graphics.draw_sprites(self.surface)

        expected = self.graphics.get_sprite_color(1, 0)
        self.assertEqual(self.surface.get_at((0, 0)), expected)

    def test_mode_2_to_3(self):
        self.graphics.step(80)
        self.assertEqual(self.graphics.mode, 3)

    def test_mode_3_to_0(self):
        self.graphics.step(80 + 172)
        self.assertEqual(self.graphics.mode, 0)

    def test_scanline_advance(self):
        self.graphics.step(456)
        self.assertEqual(self.graphics.LY, 1)
        self.assertEqual(self.graphics.mode, 2)

    def test_vblank_entry(self):
        self.graphics.step(456 * 144)

        self.assertEqual(self.graphics.LY, 144)
        self.assertEqual(self.graphics.mode, 1)
        self.assertTrue(self.memory.read(0xFF0F) & 1)

    def test_new_frame(self):
        self.graphics.step(456 * 154)

        self.assertEqual(self.graphics.LY, 0)
        self.assertEqual(self.graphics.mode, 2)

    def test_mode_2_stat_interrupt(self):
        self.memory.write(0xFF41, 0x20)

        self.graphics.step(1)

        self.assertTrue(self.memory.read(0xFF0F) & 2)

    def test_mode_0_stat_interrupt(self):
        self.memory.write(0xFF41, 0x08)

        self.graphics.step(80 + 172)

        self.assertTrue(self.memory.read(0xFF0F) & 2)

    def test_lyc_interrupt(self):
        self.memory.write(0xFF45, 1)
        self.memory.write(0xFF41, 0x40)

        self.graphics.step(456)

        self.assertEqual(self.graphics.LY, 1)
        self.assertTrue(self.memory.read(0xFF0F) & 2)

    def test_render_scanline_only_changes_one_line(self):
        self.write_tile(1, 1)
        self.write_map_tile(1)

        self.surface.fill((10, 10, 10))
        self.graphics.render_scanline(self.surface, 50)

        untouched = (10, 10, 10)
        self.assertEqual(self.surface.get_at((0, 49)), untouched)
        self.assertEqual(self.surface.get_at((0, 51)), untouched)

    def test_invalid_scanline(self):
        self.surface.fill((10, 10, 10))
        self.graphics.render_scanline(self.surface, 144)

        self.assertEqual(self.surface.get_at((0, 0)), (10, 10, 10))


if __name__ == "__main__":
    unittest.main(verbosity=2)
