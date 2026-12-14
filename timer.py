class Timer:
    def __init__(self):
        self.DIV = 0
        self.TIMA = 0
        self.TMA = 0
        self.TAC = 0
        self.interrupt = False
        self.frequencies = [1024, 16, 64, 256]   # in dots (T-cycles): 4096, 262144, 65536, 16384 Hz
        self.timer_counter = 0
        
    def step(self, cycles):
        self.DIV = (self.DIV + cycles) & 0xFFFF
        if self.timer_enabled():
            self.timer_counter += cycles
            frequency = self.frequencies[self.TAC & 0x03]
            while self.timer_counter >= frequency:
                self.timer_counter -= frequency
                if self.TIMA >= 0xFF:
                    self.interrupt = True
                    self.TIMA = self.TMA
                else:
                    self.TIMA += 1
    def cycles_until_tick(self):
        if not self.timer_enabled():
            return 1 << 30
        return max(1, self.frequencies[self.TAC & 0x03] - self.timer_counter)
    def write_div(self, value):
        self.DIV = 0
        self.timer_counter = 0
    def write_tima(self, value):
        self.TIMA = value & 0xFF
    def write_tma(self,value):
        self.TMA = value & 0xFF
    def write_tac(self, value):
        self.TAC = value & 0xFF
    def timer_enabled(self):
        return (self.TAC >> 2) & 1