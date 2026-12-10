class Cartridge:
    def __init__(self):
        self.rom = b""

    def load(self, filename):
        with open(filename, "rb") as f:
            self.rom = f.read()
        return self.rom
