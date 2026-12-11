import random

class Graphics:
    def __init__(self, memory):
        self.memory = memory
        self.memory.graphics = self
        self.framebuffer = [[0] * 160 for _ in range(144)]
        self.SCX = 0
        self.SCY = 0
        self.LY = 0
        self.mode_clock = 0
        self.mode = 2
        self.lcd_was_enabled = False
        self.colors = [(255, 255, 255),
                       (170, 170, 170),
                       (85, 85, 85),
                       (0, 0, 0)]
        self.window_line = 0
        self.stat_irq_line = False
        self.bg_priority = [[False] * 160 for _ in range(144)]
        self.surface = None
        
    def reset_window_line(self):
        self.window_line = 0
    def set_mode(self, mode):
        self.mode = mode
        self.update_stat()
        self.update_stat_interrupt()
    def update_mode(self):
        if self.LY >= 144:
            self.set_mode(1)
        else:
            self.set_mode(2) 
    def advance_scanline(self):
        self.LY += 1
        self.mode_clock = 0

        if self.LY == 144:
            self.set_mode(1)
            self.request_interrupt(0)

        elif self.LY > 153:
            self.LY = 0
            self.reset_window_line()
            self.set_mode(2)
        self.update_stat()
        self.update_stat_interrupt()
    def get_ly(self):
        return self.LY
    def get_lyc(self):
        return self.memory.read(0xFF45)
    def lyc_equal(self):
        return self.LY == self.get_lyc()
    def step(self, cycles):
        if not self.lcd_enabled():
            self.LY = 0
            self.mode = 0
            self.mode_clock = 0
            self.stat_irq_line = False
            self.lcd_was_enabled = False
            self.update_stat()
            return
        if not self.lcd_was_enabled:
            self.LY = 0
            self.mode_clock = 0
            self.set_mode(2)
            self.lcd_was_enabled = True
        while cycles > 0:
            if self.LY >= 144:
                duration = 456
            elif self.mode == 2:
                duration = 80
            elif self.mode == 3:
                duration = 172
            else:
                duration = 204
            remaining = duration - self.mode_clock
            elapsed = min(cycles, remaining)
            self.mode_clock += elapsed
            cycles -= elapsed
            if self.mode_clock >= duration:
                self.mode_clock -= duration
                if self.LY >= 144:
                    self.advance_scanline()
                elif self.mode == 2:
                    self.set_mode(3)
                elif self.mode == 3:
                    if self.surface is not None:
                        self.render_scanline(self.surface, self.LY)
                    self.set_mode(0)
                elif self.mode == 0:
                    self.advance_scanline()
                    if self.LY < 144:
                        self.set_mode(2)
        self.update_stat()
        self.update_stat_interrupt()
    def get_tile(self, tile_id, bank=0):
        address = self.get_tile_address(tile_id)
        tile_data = []

        for i in range(16):
            tile_data.append(self.memory.read_vram(address + i, bank))

        return self.decode_tile(tile_data)
    def get_tile_attributes(self, map_base, x, y):
        address = map_base + y * 32 + x
        return self.memory.read_vram(address, 1)

    def decode_tile_row(self,low, high):
        pixels = []
        # each bit is a pixels color. bit 7 of both bytes = pixel 0 color, bit 6 of both bytes = pixel 1 color
        for x in range(8):
            low_bit = (low >> (7 - x)) & 1
            high_bit = (high >> (7 - x)) & 1  
            color = (high_bit << 1) | low_bit 
            pixels.append(color)
        return pixels
   
    def decode_tile(self, tile_data):
        tiles = []
        for x in range(8):
            low = tile_data[x * 2]
            high = tile_data[x * 2 + 1]
            decoded = self.decode_tile_row(low, high)
            tiles.append(decoded)
        return tiles
    def decode_tile_attributes(self, attributes):
        palette = attributes & 0x07
        bank = (attributes >> 3) & 0x01
        x_flip = bool(attributes & 0x20)
        y_flip = bool(attributes & 0x40)
        priority = bool(attributes & 0x80)

        return palette, bank, x_flip, y_flip, priority
    def draw_tile(self, surface, tile_id, x, y, palette=0, bank=0, x_flip=False, y_flip=False, priority=False):
        tile = self.get_tile(tile_id, bank)

        for tile_y in range(8):
            for tile_x in range(8):
                screen_x = x + tile_x
                screen_y = y + tile_y

                if not (0 <= screen_x < 160 and 0 <= screen_y < 144):
                    continue

                source_x = 7 - tile_x if x_flip else tile_x
                source_y = 7 - tile_y if y_flip else tile_y

                color_id = tile[source_y][source_x]

                self.framebuffer[screen_y][screen_x] = color_id
                self.bg_priority[screen_y][screen_x] = priority

                color = self.get_background_color(color_id, palette)
                surface.set_at((screen_x, screen_y), color)
    def draw_background(self, surface, start_y=0, end_y=144):
        if start_y == 0:
            self.framebuffer = [[0] * 160 for _ in range(144)]
            self.bg_priority = [[False] * 160 for _ in range(144)]
        self.update_scroll()

        tile_cache = {}

        for screen_y in range(start_y, end_y):
            for screen_x in range(160):
                world_x = (screen_x + self.SCX) & 0xFF
                world_y = (screen_y + self.SCY) & 0xFF

                tile_x = world_x // 8
                tile_y = world_y // 8
                pixel_x = world_x % 8
                pixel_y = world_y % 8

                map_base = self.get_bg_tile_map_base()
                map_address = map_base + tile_y * 32 + tile_x

                tile_id = self.memory.read_vram(map_address, 0)
                attributes = self.memory.read_vram(map_address, 1)

                palette, bank, x_flip, y_flip, priority = self.decode_tile_attributes(attributes)

                key = (tile_id, bank)

                if key not in tile_cache:
                    tile_cache[key] = self.get_tile(tile_id, bank)

                tile = tile_cache[key]

                if x_flip:
                    pixel_x = 7 - pixel_x

                if y_flip:
                    pixel_y = 7 - pixel_y

                color_id = tile[pixel_y][pixel_x]

                self.framebuffer[screen_y][screen_x] = color_id
                self.bg_priority[screen_y][screen_x] = priority

                color = self.get_background_color(color_id, palette)
                surface.set_at((screen_x, screen_y), color)
    def world_to_screen(self, world_x, world_y):
        screen_x = (world_x - self.SCX) % 256
        screen_y = (world_y - self.SCY) % 256
        return screen_x, screen_y
    def screen_to_world(self, screen_x, screen_y):
        world_x = screen_x + self.memory.read(0xFF43)
        world_y  = screen_y + self.memory.read(0xFF42)
        return world_x, world_y
    def update_scroll(self):
        self.SCX = self.memory.read(0xFF43) #SCX
        self.SCY = self.memory.read(0xFF42) #SCY
    def get_tile_id(self, x, y):
        address = self.get_bg_tile_map_base() + y * 32 + x
        return self.memory.read_vram(address, 0)
    def get_lcdc(self):
        return self.memory.read(0xFF40) 
        """
        76543210 
        |||||||| 
        |||||||| 
        |||||___ Bit 0: BG enabled 
        |||______ Bit 3: BG tile map 
        ||_______ Bit 4: Tile data mode 
        |________ Bit 7: LCD enabled 
        """
    def lcd_enabled(self):
        return bool(self.get_lcdc() & 0x80) # bit 7 of LCDC (0xFF40)
    def bg_enabled(self):
        return bool(self.get_lcdc() & 0x01)
    def get_bg_tile_map_base(self):
        """
        The two background maps are: 
        0x9800–0x9BFF 
        0x9C00–0x9FFF 
        00001000 of lcdc tells us which one we are using
        """
        if self.get_lcdc() & 0x08:
            return 0x9C00
        return 0x9800
    def get_tile_address(self, tile_id):
        if self.get_lcdc() & 0x10:
            return 0x8000 + tile_id * 16
        if tile_id >= 128:
            tile_id -= 256
        return 0x9000 + tile_id * 16
    def print_tile_map_row(self, y):
        values = []
        for x in range(32):
            values.append(
                f"{self.get_tile_id(x, y):02X}"
            )
        print(" ".join(values))
    def get_background_color(self, color_id, palette):
        index = palette * 8 + color_id * 2
        low = self.memory.bg_palette_ram[index]
        high = self.memory.bg_palette_ram[index + 1]
        color = low | (high << 8)

        red = color & 0x1F
        green = (color >> 5) & 0x1F
        blue = (color >> 10) & 0x1F

        return (
            (red * 255) // 31,
            (green * 255) // 31,
            (blue * 255) // 31
        )
    def window_enabled(self):
        return bool(self.get_lcdc() & 0x20)
    def get_window_tile_map_base(self):
        if self.get_lcdc() & 0x40:
            return 0x9C00
        return 0x9800
    def draw_window(self, surface, start_y=0, end_y=144):
        if not self.window_enabled():
            return
        wx = self.memory.read(0xFF4B)
        wy = self.memory.read(0xFF4A)
        window_x = wx - 7
        if wx > 166 or wy >= 144:
            return
        for screen_y in range(max(wy, start_y), min(end_y, 144)):
            window_line = screen_y - wy
            tile_y = window_line // 8
            pixel_y = window_line % 8

            for tile_x in range(32):
                map_address = self.get_window_tile_map_base() + tile_y * 32 + tile_x
                tile_id = self.memory.read_vram(map_address, 0)
                attributes = self.memory.read_vram(map_address, 1)

                palette, bank, x_flip, y_flip, priority = self.decode_tile_attributes(attributes)

                tile = self.get_tile(tile_id, bank)

                for pixel_x in range(8):
                    screen_x = window_x + tile_x * 8 + pixel_x

                    if not 0 <= screen_x < 160:
                        continue

                    source_x = 7 - pixel_x if x_flip else pixel_x
                    source_y = 7 - pixel_y if y_flip else pixel_y

                    color_id = tile[source_y][source_x]

                    self.framebuffer[screen_y][screen_x] = color_id
                    self.bg_priority[screen_y][screen_x] = priority

                    color = self.get_background_color(color_id, palette)
                    surface.set_at((screen_x, screen_y), color)
    def get_sprite(self, index):
        address = 0xFE00 + index * 4
        y_pos = self.memory.read_oam(address)
        x_pos = self.memory.read_oam(address + 1)
        tile_id = self.memory.read_oam(address + 2)
        attributes = self.memory.read_oam(address + 3)
        return y_pos, x_pos, tile_id, attributes
    def get_sprite_attributes(self, attributes):
        # Bit 7: Sprite behind background
        priority = bool(attributes & 0x80)
        # Bit 6: Flip sprite vertically
        y_flip = bool(attributes & 0x40)
        # Bit 5: Flip sprite horizontally
        x_flip = bool(attributes & 0x20)
        # Bit 4: Select palette 0 or 1
        palette = attributes & 0x07
        # Bit 3: VRAM bank (0 or 1)
        vramBank = (attributes >> 3) & 0x01
        return priority, y_flip, x_flip, palette, vramBank
    def get_sprite_height(self):    
        if self.get_lcdc() & 0x04:        
            return 16    
        return 8 
    def get_sprite_tile_id(self, tile_id):    
        if self.get_sprite_height() == 16:        
            return tile_id & 0xFE    
        return tile_id 
    def get_sprite_color(self, color_id, palette):
        index = palette * 8 + color_id * 2
        low = self.memory.obj_palette_ram[index]
        high = self.memory.obj_palette_ram[index + 1]
        color = low | (high << 8)

        red = color & 0x1F
        green = (color >> 5) & 0x1F
        blue = (color >> 10) & 0x1F

        return (
            (red * 255) // 31,
            (green * 255) // 31,
            (blue * 255) // 31
        )
    def draw_sprites(self, surface, start_y=0, end_y=144):
        if not self.get_lcdc() & 0x02:
            return

        height = self.get_sprite_height()
        lcdc = self.get_lcdc()
        bg_priority_enabled = bool(lcdc & 0x01)

        tile_cache = {}

        for screen_y in range(start_y, end_y):
            selected = []

            for index in range(40):
                y, x, tile_id, attributes = self.get_sprite(index)
                sprite_y = y - 16

                if sprite_y <= screen_y < sprite_y + height:
                    selected.append((index, y, x, tile_id, attributes))

                    if len(selected) == 10:
                        break
            if self.memory.read(0xFF6C) & 0x01:
                selected.sort(key=lambda sprite: (sprite[2], sprite[0]))

            sprite_line = [None] * 160

            for index, y, x, tile_id, attributes in selected:
                screen_x = x - 8
                screen_sprite_y = y - 16

                if x == 0 or x >= 168:
                    continue

                priority, y_flip, x_flip, palette, bank = self.get_sprite_attributes(attributes)

                if height == 16:
                    tile_id &= 0xFE

                source_y = screen_y - screen_sprite_y

                if y_flip:
                    source_y = height - 1 - source_y

                current_tile = tile_id + source_y // 8
                row = source_y % 8

                key = (current_tile, bank)

                if key not in tile_cache:
                    tile_cache[key] = self.get_sprite_tile(current_tile, bank)

                tile = tile_cache[key]

                for tile_x in range(8):
                    pixel_x = screen_x + tile_x

                    if not 0 <= pixel_x < 160:
                        continue

                    if sprite_line[pixel_x] is not None:
                        continue

                    source_x = 7 - tile_x if x_flip else tile_x
                    color_id = tile[row][source_x]

                    if color_id == 0:
                        continue

                    sprite_line[pixel_x] = (color_id, palette, priority)

            for screen_x, sprite_pixel in enumerate(sprite_line):
                if sprite_pixel is None:
                    continue

                color_id, palette, sprite_priority = sprite_pixel
                bg_color_id = self.framebuffer[screen_y][screen_x]
                bg_tile_priority = self.bg_priority[screen_y][screen_x]

                if bg_priority_enabled and bg_color_id != 0:
                    if bg_tile_priority:
                        continue

                    if sprite_priority:
                        continue

                color = self.get_sprite_color(color_id, palette)
                surface.set_at((screen_x, screen_y), color)
    def get_scaleline_sprites(self, ly):
        sprites = []
        height = self.get_sprite_height()
        for index in range(40):
            y, x, tile_id, attributes = self.get_sprite(index)
            screen_y = y - 16
            if screen_y <= ly < screen_y + height:
                sprites.append(index)
                if len(sprites) == 10:
                    break
        return sprites
    def request_interrupt(self, bit):
        interrupt_flags = self.memory.read(0xFF0F)
        self.memory.write(0xFF0F, interrupt_flags | (1 << bit)) 
    def get_stat(self):
        stat = self.memory.read(0xFF41) & 0x78
        stat |= self.mode & 0x03
        if self.lyc_equal():
            stat |= 0x04
        return stat | 0x80
    def update_stat(self):
        self.memory.io[0x41] = self.get_stat()
    def update_stat_interrupt(self):
        stat = self.get_stat()
        combination = (stat & (1 << 3) and self.mode == 0) | (stat & (1 << 4) and self.mode == 1) | (stat & (1 << 5) and self.mode == 2) | (stat & (1 << 6) and self.lyc_equal())
        if combination and not self.stat_irq_line:
            self.request_interrupt(1)
        self.stat_irq_line = bool(combination)
    def print_oam(self):
        for index in range(40):
            y_pos, x_pos, tile_id, attributes = self.get_sprite(index)
            print(f"Sprite {index} | X: {x_pos} | Y: {y_pos} | Tile ID: {tile_id} | Attributes: {attributes}")
    def print_sprite_attributes(self, attributes):
        priority, y_flip, x_flip, palette, vram_bank = self.get_sprite_attributes(attributes)
        print(f"Priority: {priority} Vertical Flip: {y_flip} Horizontal Flip: {x_flip} Palette: {palette} VRAM Bank: {vram_bank}")
    def get_sprite_tile(self, tile_id, bank=0):
        address = 0x8000 + tile_id * 16
        tile_data = []

        for i in range(16):
            tile_data.append(self.memory.read_vram(address + i, bank))

        return self.decode_tile(tile_data)
    def render_scanline(self, surface, ly):
        if not 0 <= ly < 144:
            return

        self.draw_background(surface, ly, ly + 1)
        self.draw_window(surface, ly, ly + 1)
        self.draw_sprites(surface, ly, ly + 1)
    