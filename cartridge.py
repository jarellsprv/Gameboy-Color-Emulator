

class Cartridge:
    def __int__(self):
        pass
    
    def load(self, filename):
        
        with open(filename, "rb") as f:
            return list(f.read())