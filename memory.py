from timer import Timer

class Memory:
    def __init__(self):
        self.data = [0] * 0x10000
        self.rom = bytearray(0x8000)
        self.vram = bytearray(0x2000)
        self.vram_banks = [self.vram, bytearray(0x2000)]
        self.vbk = 0
        self.eram = bytearray(0x2000)
        self.wram_banks = [bytearray(0x1000) for _ in range(8)]
        self.svbk = 1
        self.oam = bytearray(0xA0)
        self.io = bytearray(0x80)
        self.hram = bytearray(0x7F)
        self.timer = Timer()
        self.IE = 0
        self.IF = 0
        self.bg_palette_ram = bytearray(0x40)
        self.obj_palette_ram = bytearray(0x40)
        self.bgpi = 0
        self.obpi = 0
        self.graphics = None
        self.joypad_select = 0x30
        self.joypad_directions = 0x0F
        self.joypad_buttons = 0x0F
        # cartridge / bank switching
        self.rom_data = bytearray(0x8000)
        self.mbc = 0
        self.cgb_mode = True
        self.ram_enabled = False
        self.rom_bank = 1
        self.rom_bank_high = 0
        self.ram_bank = 0
        self.banking_mode = 0
        self.rtc_select = 0
        
    def load_rom(self, rom):
        # keeps the whole cartridge in rom_data. self.rom is only the 0x0000-0x7FFF window the CPU sees,
        # it gets refreshed whenever the game switches banks, so reads stay as simple as before
        self.rom_data = bytearray(rom)
        if len(self.rom_data) < 0x8000:
            self.rom_data += bytearray(0x8000 - len(self.rom_data))
        cartridge_type = self.rom_data[0x147]
        if cartridge_type in (0x01, 0x02, 0x03):
            self.mbc = 1
        elif cartridge_type in (0x0F, 0x10, 0x11, 0x12, 0x13):
            self.mbc = 3
        elif cartridge_type in (0x19, 0x1A, 0x1B, 0x1C, 0x1D, 0x1E):
            self.mbc = 5
        else:
            self.mbc = 0
        ram_sizes = {0: 0, 1: 0x800, 2: 0x2000, 3: 0x8000, 4: 0x20000, 5: 0x10000}
        ram_size = ram_sizes.get(self.rom_data[0x149], 0x2000)
        self.eram = bytearray(max(ram_size, 0x2000))
        # 0x80 = works on both, 0xC0 = Game Boy Color only. Anything else is a plain Game Boy game
        self.cgb_mode = self.rom_data[0x143] in (0x80, 0xC0)
        self.ram_enabled = False
        self.rom_bank = 1
        self.rom_bank_high = 0
        self.ram_bank = 0
        self.banking_mode = 0
        self.rtc_select = 0
        self.rom = bytearray(self.rom_data[:0x8000])
        self.update_rom_banks()
    def update_rom_banks(self):
        bank_count = max(1, len(self.rom_data) // 0x4000)
        bank0 = 0
        if self.mbc == 1:
            bank = (self.rom_bank_high << 5) | self.rom_bank
            if self.banking_mode == 1:
                bank0 = (self.rom_bank_high << 5) % bank_count
        elif self.mbc == 5:
            bank = (self.rom_bank_high << 8) | self.rom_bank
        elif self.mbc == 3:
            bank = self.rom_bank
        else:
            bank = 1
        bank %= bank_count
        self.rom[0x0000:0x4000] = self.rom_data[bank0 * 0x4000:(bank0 + 1) * 0x4000]
        self.rom[0x4000:0x8000] = self.rom_data[bank * 0x4000:(bank + 1) * 0x4000]
    def write_mbc(self, address, value):
        value &= 0xFF
        if self.mbc == 1:
            if address < 0x2000:
                self.ram_enabled = (value & 0x0F) == 0x0A
            elif address < 0x4000:
                self.rom_bank = value & 0x1F
                if self.rom_bank == 0:
                    self.rom_bank = 1
            elif address < 0x6000:
                self.rom_bank_high = value & 0x03
                self.ram_bank = self.rom_bank_high
            else:
                self.banking_mode = value & 0x01
        elif self.mbc == 3:
            if address < 0x2000:
                self.ram_enabled = (value & 0x0F) == 0x0A
            elif address < 0x4000:
                self.rom_bank = value & 0x7F
                if self.rom_bank == 0:
                    self.rom_bank = 1
            elif address < 0x6000:
                self.rtc_select = value
                self.ram_bank = value & 0x03
        elif self.mbc == 5:
            if address < 0x2000:
                self.ram_enabled = (value & 0x0F) == 0x0A
            elif address < 0x3000:
                self.rom_bank = value
            elif address < 0x4000:
                self.rom_bank_high = value & 0x01
            elif address < 0x6000:
                self.ram_bank = value & 0x0F
        else:
            return
        self.update_rom_banks()
    def get_ram_offset(self, address):
        if self.mbc == 1 and self.banking_mode == 0:
            bank = 0
        else:
            bank = self.ram_bank
        return (bank * 0x2000 + address - 0xA000) % len(self.eram)
        
    def read(self, address):
        if address < 0x8000:
            return self.rom[address]
        if 0x8000 <= address <= 0x9FFF:
            if self.graphics is not None and self.graphics.mode == 3:
                return 0xFF
            return self.vram_banks[self.vbk][address - 0x8000]
        if 0xA000 <= address <= 0xBFFF:
            if self.mbc != 0 and not self.ram_enabled:
                return 0xFF
            if self.mbc == 3 and self.rtc_select >= 0x08:
                return 0x00
            return self.eram[self.get_ram_offset(address)]
        if 0xC000 <= address <= 0xCFFF:
            return self.wram_banks[0][address - 0xC000]
        if 0xD000 <= address <= 0xDFFF:
            return self.wram_banks[self.svbk][address - 0xD000]
        if 0xE000 <= address <= 0xFDFF:
            return self.read(address - 0x2000)
        if 0xFE00 <= address <= 0xFE9F:
            if self.graphics is not None and self.graphics.mode in (2, 3):
                return 0xFF
            return self.oam[address - 0xFE00]
        if 0xFF80 <= address <= 0xFFFE:
            return self.hram[address - 0xFF80]
        if address == 0xFFFF:
            return self.IE
        if 0xFEA0 <= address <= 0xFEFF:
            return 0xFF
        if 0x0000 <= address <= 0x7FFF:
            return self.rom[address]
        if 0xFF00 <= address <= 0xFF7F:
            if address == 0xFF00:
                result = 0x0F
                if not self.joypad_select & 0x10:
                    result &= self.joypad_directions
                if not self.joypad_select & 0x20:
                    result &= self.joypad_buttons
                return 0xC0 | self.joypad_select | result
            if address == 0xFF04:
                return (self.timer.DIV >> 8) & 0xFF
            if address == 0xFF05:
                return self.timer.TIMA
            if address == 0xFF06:
                return self.timer.TMA
            if address == 0xFF07:
                return self.timer.TAC
            if address == 0xFF0F:
                return self.IF
            if address == 0xFF44:
                return self.graphics.LY if self.graphics is not None else 0
            if address == 0xFF4F:
                return 0xFE | self.vbk
            if address == 0xFF68:
                return self.bgpi & 0xBF
            if address == 0xFF69:
                return self.bg_palette_ram[self.bgpi & 0x3F]
            if address == 0xFF70:
                return 0xF8 | self.svbk
            if address == 0xFF6A:
                return self.obpi & 0xBF
            if address == 0xFF6B:
                return self.obj_palette_ram[self.obpi & 0x3F]
            return self.io[address - 0xFF00]
        
        return self.data[address]

    def write(self, address, value):
        if 0x8000 <= address <= 0x9FFF:
            if self.graphics is not None and self.graphics.mode == 3:
                return
            if self.vram_banks[self.vbk][address - 0x8000] != value & 0xFF:
                self.vram_banks[self.vbk][address - 0x8000] = value & 0xFF
                if self.graphics is not None:
                    self.graphics.tile_cache.clear()
            return
        if 0xA000 <= address <= 0xBFFF:
            if self.mbc != 0 and not self.ram_enabled:
                return
            if self.mbc == 3 and self.rtc_select >= 0x08:
                return
            self.eram[self.get_ram_offset(address)] = value & 0xFF
            return
        if 0xC000 <= address <= 0xCFFF:
            self.wram_banks[0][address - 0xC000] = value & 0xFF
            return
        if 0xD000 <= address <= 0xDFFF:
            self.wram_banks[self.svbk][address - 0xD000] = value & 0xFF
            return
        if 0xE000 <= address <= 0xFDFF:
            self.write(address - 0x2000, value)
            return
        if 0xFE00 <= address <= 0xFE9F:
            if self.graphics is not None and self.graphics.mode in (2, 3):
                return
            self.oam[address - 0xFE00] = value & 0xFF
            return
        if 0xFF80 <= address <= 0xFFFE:
            self.hram[address - 0xFF80] = value & 0xFF
            return
        if address == 0xFFFF:
            self.IE = value & 0xFF
            return
        if 0xFEA0 <= address <= 0xFEFF:
            return
        if 0x0000 <= address <= 0x7FFF:
            self.write_mbc(address, value)
            return
        if address == 0xFF0F:
            self.IF = value & 0x1F
            return
        if address == 0xFF70:
            self.svbk = value & 0x07
            if self.svbk == 0:
                self.svbk = 1
            return
        if address == 0xFF46:
            self.io[0x46] = value & 0xFF
            self.dma_transfer(value)
            return
        if address == 0xFF45:
            self.io[0x45] = value & 0xFF
            if self.graphics is not None:
                self.graphics.update_stat()
                self.graphics.update_stat_interrupt()
            return
        if address == 0xFF04:
            self.timer.write_div(value)
            return
        if address == 0xFF05:
            self.timer.write_tima(value)
            return
        if address == 0xFF06:
            self.timer.write_tma(value)
            return
        if address == 0xFF07:
            self.timer.write_tac(value)
            return
        if address == 0xFF4F:
            self.vbk = value & 0x01
            return
        if address == 0xFF68:
            self.bgpi = value & 0xBF
            return
        if address == 0xFF69:
            self.bg_palette_ram[self.bgpi & 0x3F] = value & 0xFF
            if self.bgpi & 0x80:
                self.bgpi = (self.bgpi & 0x80) | ((self.bgpi + 1) & 0x3F)
            return
        if address == 0xFF6A:
            self.obpi = value & 0xBF
            return
        if address == 0xFF6B:
            self.obj_palette_ram[self.obpi & 0x3F] = value & 0xFF
            if self.obpi & 0x80:
                self.obpi = (self.obpi & 0x80) | ((self.obpi + 1) & 0x3F)
            return
        if address == 0xFF00:
            self.joypad_select = value & 0x30
            return
        if 0xFF00 <= address <= 0xFF7F:
            self.io[address - 0xFF00] = value & 0xFF
            return

    def read_vram(self, address, bank):
        if not 0x8000 <= address <= 0x9FFF:
            raise ValueError("Invalid VRAM address")
        if bank not in (0, 1):
            raise ValueError("Invalid VRAM bank")
        return self.vram_banks[bank][address - 0x8000]

    def write_vram(self, address, bank, value):
        if not 0x8000 <= address <= 0x9FFF:
            raise ValueError("Invalid VRAM address")
        if bank not in (0, 1):
            raise ValueError("Invalid VRAM bank")
        self.vram_banks[bank][address - 0x8000] = value & 0xFF
        if self.graphics is not None:
            self.graphics.tile_cache.clear()
    def read_oam(self, address):
        if not 0xFE00 <= address <= 0xFE9F:
            raise ValueError("Invalid OAM address")
        return self.oam[address - 0xFE00]
    def set_joypad_button(self, button, pressed):
        old_value = self.read(0xFF00) & 0x0F

        buttons = {
            "right": (self.joypad_directions, 0),
            "left": (self.joypad_directions, 1),
            "up": (self.joypad_directions, 2),
            "down": (self.joypad_directions, 3),
            "a": (self.joypad_buttons, 0),
            "b": (self.joypad_buttons, 1),
            "select": (self.joypad_buttons, 2),
            "start": (self.joypad_buttons, 3)
        }

        if button not in buttons:
            raise ValueError("Invalid joypad button")

        state, bit = buttons[button]

        if button in ("right", "left", "up", "down"):
            if pressed:
                self.joypad_directions &= ~(1 << bit)
            else:
                self.joypad_directions |= 1 << bit
        else:
            if pressed:
                self.joypad_buttons &= ~(1 << bit)
            else:
                self.joypad_buttons |= 1 << bit

        new_value = self.read(0xFF00) & 0x0F

        if old_value & ~new_value:
            self.IF |= 0x10
    def dma_transfer(self, value):
        source = (value & 0xFF) << 8

        for i in range(0xA0):
            address = source + i

            if 0x8000 <= address <= 0x9FFF:
                data = self.vram_banks[self.vbk][address - 0x8000]
            elif 0xFE00 <= address <= 0xFE9F:
                data = self.oam[address - 0xFE00]
            else:
                data = self.read(address)

            self.oam[i] = data