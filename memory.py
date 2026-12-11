from timer import Timer

class Memory:
    def __init__(self):
        self.data = [0] * 0x10000
        self.rom = bytearray(0x8000)
        self.vram = bytearray(0x2000)
        self.vram_banks = [self.vram, bytearray(0x2000)]
        self.vbk = 0
        self.eram = bytearray(0x2000)
        self.wram = bytearray(0x2000)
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
        
    def read(self, address):
        if 0x8000 <= address <= 0x9FFF:
            if self.graphics is not None and self.graphics.mode == 3:
                return 0xFF
            return self.vram_banks[self.vbk][address - 0x8000]
        if 0xA000 <= address <= 0xBFFF:
            return self.eram[address - 0xA000]
        if 0xC000 <= address <= 0xDFFF:
            return self.wram[address - 0xC000]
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
            if address == 0xFF4F:
                return 0xFE | self.vbk
            if address == 0xFF68:
                return self.bgpi & 0xBF
            if address == 0xFF69:
                return self.bg_palette_ram[self.bgpi & 0x3F]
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
            self.vram_banks[self.vbk][address - 0x8000] = value & 0xFF
            return
        if 0xA000 <= address <= 0xBFFF:
            self.eram[address - 0xA000] = value & 0xFF
            return
        if 0xC000 <= address <= 0xDFFF:
            self.wram[address - 0xC000] = value & 0xFF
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
            return
        if address == 0xFF0F:
            self.IF = value & 0x1F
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
    def read_oam(self, address):
        if not 0xFE00 <= address <= 0xFE9F:
            raise ValueError("Invalid OAM address")
        return self.oam[address - 0xFE00]