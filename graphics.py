class Graphics:
    def __init__(self, memory):
        self.memory = memory
        self.framebuffer = [[0] * 160 for _ in range(144)]
        self.SCX = 0
        self.SCY = 0
        self.LY = 0
        self.mode_clock = 0
        self.mode = 2
        self.colors = [(255, 255, 255),
                       (170, 170, 170),
                       (85, 85, 85),
                       (0, 0, 0)]
        self.window_line = 0
    def reset_window_line(self):
        self.window_line = 0
    def set_mode(self, mode):
        self.mode = mode
    def update_mode(self):
        if self.LY >= 144:
            self.set_mode(1)
        else:
            self.set_mode(2) 
    def advance_scanline(self):
        self.LY += 1
        if self.LY == 144:
            self.request_interrupt(0)
            if self.LY > 153:
                self.LY = 0
                self.reset_window_line()  
                self.mode_clock = 0
                self.update_mode()
    def get_ly(self):
        return self.LY
    def get_lyc(self):
        return self.memory.read(0xFF45)
    def lyc_equal(self):
        return self.LY == self.get_lyc()
    def step(self, cycles):
        while cycles > 0:
            if self.LY < 144:
                if self.mode == 2:
                    duration = 80
                elif self.mode == 3:
                    duration = 172
                else:
                    duration = 204
            else:
                duration = 456
            remaining = duration - self.mode_clock
            elapsed = min(cycles, remaining)
            self.mode_clock += elapsed
            cycles -= elapsed
            if self.mode_clock >= duration:
                if self.LY >= 144:
                    self.advance_scanline()
                elif self.mode == 2:
                    self.mode_clock = 0
                    self.set_mode(3)
                elif self.mode == 3:
                    self.mode_clock = 0
                    self.set_mode(0)
                else:
                    self.advance_scanline()
    def get_tile(self, tile_id):
        address = self.get_tile_address(tile_id)
        tile_data = []
        
        for i in range(16):
            tile_data.append(self.memory.read(address + i))
            
        return self.decode_tile(tile_data)
    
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
    
    def draw_tile(self, surface, tile_id, x, y):
        tile = self.get_tile(tile_id)
        
        for tile_y in range(8):
            for tile_x in range(8):
                
                screen_x = x + tile_x
                screen_y = y + tile_y
                
                if 0 <= screen_x < 160 and 0 <= screen_y < 144:
                    color_id = tile[tile_y][tile_x]
                    self.framebuffer[screen_y][screen_x] = color_id 
                    color = self.get_background_color(color_id)
                    surface.set_at((screen_x, screen_y),color)       
    def draw_background(self, surface):
        self.framebuffer = [[0] * 160 for _ in range(144)] 
        if not self.bg_enabled():
            surface.fill(self.colors[0])
            return
        self.update_scroll()
        for tile_y in range(32):
            for tile_x in range(32):
                tile_id = self.get_tile_id(tile_x, tile_y)
                world_x = tile_x * 8
                world_y = tile_y * 8
                screen_x, screen_y = self.world_to_screen(world_x, world_y)
                
                self.draw_tile(surface, tile_id, screen_x, screen_y)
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
        return self.memory.read(self.get_bg_tile_map_base() + y * 32 +x)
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
    def get_background_color(self, color_id):
        bgp = self.memory.read(0xFF47)
        shade_id = (bgp >> (color_id * 2)) & 0x03
        return self.colors[shade_id]
    def window_enabled(self):
        return bool(self.get_lcdc() & 0x20)
    def get_window_tile_map_base(self):
        if self.get_lcdc() & 0x40:
            return 0x9C00
        return 0x9800
    def draw_window(self, surface):
        if not self.window_enabled():
            return
        wx = self.memory.read(0xFF4B)
        wy = self.memory.read(0xFF4A)
        window_x = wx - 7
        for tile_y in range(32):
            for tile_x in range (32):
                tile_id = self.memory.read(self.get_window_tile_map_base() + tile_y * 32 + tile_x)
                screen_x = window_x + tile_x * 8
                screen_y = wy + tile_y * 8
                self.draw_tile(surface, tile_id, screen_x, screen_y)
    def get_sprite(self, index):
        address = 0xFE00 + index * 4
        y_pos = self.memory.read(address)
        x_pos = self.memory.read(address + 1)
        tile_id = self.memory.read(address + 2)
        attributes = self.memory.read(address + 3)
        return y_pos, x_pos, tile_id, attributes
    def get_sprite_attributes(self, attributes):
        # Bit 7: Sprite behind background
        priority = bool(attributes & 0x80)
        # Bit 6: Flip sprite vertically
        y_flip = bool(attributes & 0x40)
        # Bit 5: Flip sprite horizontally
        x_flip = bool(attributes & 0x20)
        # Bit 4: Select palette 0 or 1
        palette = 1 if attributes & 0x10 else 0
        return priority, y_flip, x_flip, palette
    def get_sprite_height(self):    
        if self.get_lcdc() & 0x04:        
            return 16    
        return 8 
    def get_sprite_tile_id(self, tile_id):    
        if self.get_sprite_height() == 16:        
            return tile_id & 0xFE    
        return tile_id 
    def get_sprite_color(self, color_id, palette):    
        address = 0xFF49 if palette else 0xFF48    
        palette_data = self.memory.read(address)    
        shade_id = (palette_data >> (color_id * 2)) & 0x03    
        return self.colors[shade_id] 
    def draw_sprite(self, surface, index):    
        y, x, tile_id, attributes = self.get_sprite(index)    
        if x == 0 or x >= 168 or y == 0 or y >= 160:
            return    
        screen_x = x - 8    
        screen_y = y - 16    
        priority, y_flip, x_flip, palette = self.get_sprite_attributes(attributes) 
        height = self.get_sprite_height()    
        if height == 16:
            tile_id &= 0xFE    
            for tile_y in range(height):        
                source_y = height - 1 - tile_y if y_flip else tile_y        
                if height == 16:            
                    current_tile = tile_id + source_y // 8            
                    row = source_y % 8        
                else:            
                    current_tile = tile_id            
                    row = source_y        
                tile = self.get_tile(current_tile)        
                for tile_x in range(8):            
                    source_x = 7 - tile_x if x_flip else tile_x            
                    pixel_x = screen_x + tile_x            
                    pixel_y = screen_y + tile_y  
                    if priority and self.framebuffer[pixel_y][pixel_x] != 0:    
                        continue          
                    if not (0 <= pixel_x < 160 and 0 <= pixel_y < 144):                
                        continue 
    def draw_sprites(self, surface):
        if not self.get_lcdc() & 0x02:
            return 
        for index in range(40):
            self.draw_sprite(surface, index)
    def get_scaleline_sprites(self, ly):
        sprites = []
        height = self.get_sprite_height()
        for index in range(40):
            y, x, title_id, attributes = self.get_sprite(index)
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
    def print_oam(self):
        for index in range(40):
            y_pos, x_pos, tile_id, attributes = self.get_sprite(index)
            print(f"Sprite {index} | X: {x_pos} | Y: {y_pos} | Tile ID: {tile_id} | Attributes: {attributes}")
    def print_sprite_attributes(self, attributes):
        priority, y_flip, x_flip, palette = self.get_sprite_attributes(attributes)
        print(f"Priority: {priority} Vertical Flip: {y_flip} Horizontal Flip: {x_flip} Palette: {palette}")
    def get_sprite_tiles(self, tile_id):
        if self.get_sprite_height() == 16:        
            return tile_id, tile_id & 0xFE
        return tile_id
        
    