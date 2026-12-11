class CPU:
    def __init__(self, memory):
        
        self.memory = memory
        
        self.A = 0
        self.F = 0
        self.B = 0
        self.C = 0
        self.D = 0
        self.E = 0
        self.H = 0
        self.L = 0
        
        self.SP = 0
        self.PC = 0x100 # where execution starts on ROM boot
        self.halted = False
        self.stopped  = False
        self.ime = False
      
    def get_bc(self):
        return (self.B << 8) | self.C
    def set_bc(self, value):
        self.B = (value >> 8) & 0xFF
        self.C = value & 0xFF
    def get_de(self):
        return (self.D << 8) | self.E
    def set_de(self, value):
        self.D = (value >> 8) & 0xFF
        self.E = value & 0xFF
    def get_hl(self):
        return (self.H << 8) | self.L
    def set_hl(self, value):
        self.H = (value >> 8) & 0xFF
        self.L = value & 0xFF
    def get_pair(self, pair):
        if pair == 0:
            return self.get_bc()
        elif pair == 1:
            return self.get_de()
        elif pair == 2:
            return self.get_hl()
        elif pair == 3:
            return self.SP
    def set_pair(self, pair, value):
        if pair == 0:
            self.set_bc(value)
        elif pair == 1:
            self.set_de(value)
        elif pair == 2:
            self.set_hl(value)
        elif pair == 3:
            self.SP = value
    
    def get_flag(self,bit):
        return (self.F >> bit) & 1
    def set_flag(self, bit, value): 
        if value: 
            self.F |= (1 << bit) 
        else:
            self.F &= ~(1 << bit)
            
    def set_register(self, src, dest):
        if dest == 0:
            self.B = src
        elif dest == 1:
            self.C = src
        elif dest == 2:
            self.D = src
        elif dest == 3:
            self.E = src
        elif dest == 4:
            self.H = src
        elif dest == 5:
            self.L = src
        elif dest == 6:
            self.memory.write(self.get_hl(), src)
        elif dest == 7:
            self.A = src
    def get_register(self, src):
        if src == 0:
            return self.B
        elif src == 1:
            return self.C
        elif src == 2:
            return self.D
        elif src == 3:
            return self.E
        elif src == 4:
            return self.H
        elif src == 5:
            return self.L
        elif src == 6:
            return self.memory.read(self.get_hl())
        elif src == 7:
            return self.A
        
    def read_byte(self):
        byte = self.memory.read(self.PC) 
        self.PC += 1
        return byte
    def read_word(self):
        # gameboy is littl endian so it reads low to high
        low  = self.read_byte()
        high  = self.read_byte()
        return (high << 8) | low
    def pop_word(self):
        low = self.memory.read(self.SP)
        self.SP = (self.SP + 1) & 0xFFFF
        high = self.memory.read(self.SP)
        self.SP = (self.SP + 1) & 0xFFFF
        return (high << 8) | low
    def push_word(self, value):
        self.SP = (self.SP - 1) & 0xFFFF
        self.memory.write(self.SP, (value >> 8) & 0xFF)
        
        self.SP = (self.SP - 1) & 0xFFFF
        self.memory.write(self.SP, value & 0xFF)
         
    def add_op(self, value):
        result = self.A + value
        self.set_flag(7, (result & 0xFF) == 0)
        self.set_flag(6, 0)
        self.set_flag(5, ((self.A & 0xF) + (value & 0xF)) > 0xF)
        self.set_flag(4, result > 0xFF)
        self.A = result & 0xFF
    def adc_op(self, value):
        carry = self.get_flag(4)
        result = self.A + value + carry
        self.set_flag(7, (result & 0xFF) == 0)
        self.set_flag(6, 0)
        self.set_flag(5, ((self.A & 0xF) + (value & 0xF) + carry) > 0xF)
        self.set_flag(4, result > 0xFF)
        self.A = result & 0xFF
    def sub_op(self, value):
        result = self.A - value
        self.set_flag(7, (result & 0xFF) == 0)
        self.set_flag(6, 1)
        self.set_flag(5, ((self.A & 0xF) < (value & 0xF)))
        self.set_flag(4, self.A < value)
        self.A = result & 0xFF
        print(
            "SUB",
            hex(self.A),
            "-",
            hex(value),
            )
    def subc_op(self, value):
        carry = self.get_flag(4)
        result = self.A - value - carry
        self.set_flag(7, (result & 0xFF) == 0)
        self.set_flag(6, 1)
        self.set_flag(5, ((self.A & 0xF) < ( (value & 0xF) + carry)) )
        self.set_flag(4, self.A < value + carry)
        self.A = result & 0xFF
    def and_op(self, value):  
        self.A &= value
        self.set_flag(7, (self.A == 0) )
        self.set_flag(6, 0)
        self.set_flag(5, 1)
        self.set_flag(4, 0)
    def xor_op(self, value):
        self.A ^= value
        self.set_flag(7, (self.A == 0) )
        self.set_flag(6, 0)
        self.set_flag(5, 0)
        self.set_flag(4, 0)
    def or_op(self, value):
        self.A |= value
        self.set_flag(7, (self.A == 0) )
        self.set_flag(6, 0)
        self.set_flag(5, 0)
        self.set_flag(4, 0)
    def cp_op(self,value):
        result = self.A - value
        self.set_flag(7, (result & 0xFF) == 0)
        self.set_flag(6, 1)
        self.set_flag(5, ((self.A & 0xF) < (value & 0xF)) )
        self.set_flag(4, self.A < value)
    def inc_op(self, reg):
        value = self.get_register(reg)
        result = value + 0x1
        self.set_flag(7, (result & 0xFF ) == 0)
        self.set_flag(6, 0)
        self.set_flag(5, ((value & 0xF) + 1) > 0xF )
        self.set_register(result & 0xFF, reg)
    def dec_op(self, reg):
        value = self.get_register(reg)
        result = value - 1
        self.set_flag(7, (result & 0xFF) == 0)
        self.set_flag(6, 1)
        self.set_flag(5, ((value & 0xF) == 0))
        self.set_register(result & 0xFF, reg)
    def step(self):
        opcode = self.read_byte()
        return self.execute(opcode)
    
    def check_interrupts(self):
        pending = self.memory.read(0xFFFF) & self.memory.read(0xFF0F)
        
        if not self.ime or pending ==0:
            return 0
        if pending & 0x01:
            vector = 0x0040
            bit = 0x01
        elif pending & 0x02:
            vector = 0x0048
            bit = 0x02
        elif pending & 0x04:
            vector = 0x0050
            bit = 0x4
        elif pending & 0x08:
            vector = 0x058
            bit = 0x08
        else:
            vector = 0x0060
            bit = 0x10
        
        self.ime = False
        interrupt_flags = self.memory.read(0xFF0F)
        self.memory.write(0xFF0F, interrupt_flags & ~bit)
        self.push_word(self.PC)
        self.PC = vector
        
        return 5    

    def s8_jump(self):
        offset = self.read_byte()
        
        if offset >= 0x80:
            offset -= 0x100
        self.PC += offset
    def call_op(self, a16):
        self.push_word(self.PC)
        self.PC = a16
        
    def execute(self, opcode):
        family = opcode & 0xC0
        reg = (opcode >> 3) & 0x7
        operation = opcode & 0x7
        pair = (opcode >> 4) & 0x03
        low4 = opcode & 0xF
        if opcode == 0x00:
            return 1
        elif opcode == 0x0E:
            value = self.read_byte()
            self.C = value
            return 2
        elif opcode == 0x1E:
            value = self.read_byte()
            self.E = value
            return 2
        elif opcode == 0x2E:
            value = self.read_byte()
            self.L = value
            return 2
        elif opcode == 0x3E:
            value = self.read_byte()
            self.A = value
            return 2
        elif opcode == 0xC0:
            if self.get_flag(7) == 0:
                self.PC = self.pop_word()
                return 5
            return 2
        elif opcode == 0xC2:
            address = self.read_word()
            if self.get_flag(7) == 0:
                self.PC = address
                return 4
            return 3
        elif opcode == 0xC3:
            self.PC = self.read_word()
            return 4
        elif opcode == 0xC8:
            if self.get_flag(7) == 1:
                self.PC = self.pop_word()
                return 5
            return 2
        elif opcode ==  0xCA:
            address = self.read_word()
            if self.get_flag(7) == 1:
                self.PC = address
                return 4
            return 3
        elif opcode == 0xD0:
            if self.get_flag(4) == 0:
                self.PC = self.pop_word()
                return 5
            return 2
        elif opcode == 0xD2:
            address = self.read_word()
            if self.get_flag(4) == 0:
                self.PC = address
                return 4
            return 3
        elif opcode == 0xD8:
            if self.get_flag(4) == 1:
                self.PC = self.pop_word()
                return 5
            return 2
        elif opcode == 0xDA:
            address = self.read_word()
            if self.get_flag(4) == 1:
                self.PC = address
                return 4
            return 3
        elif opcode == 0xC9:
            self.PC = self.pop_word()
            return 4
        elif opcode ==  0xE9:
            self.PC = self.get_hl()
            return 1
        elif opcode == 0x1F:
            old = self.get_flag(4)
            flag = self.A & 0x01

            self.A = self.A >> 1
            self.A |= (old << 7)

            self.set_flag(7, 0)
            self.set_flag(6, 0)
            self.set_flag(5, 0)
            self.set_flag(4, flag)

            return 1
        elif opcode == 0x0F:
            flag = self.A & 0x1
            self.set_flag(4, flag)
            self.A = self.A >> 1
            flag = (flag << 7) & 0xFF
            self.A |= flag
            return 1
        elif opcode == 0x02:
            self.memory.write(self.get_bc(), self.A)
            return 2
        elif opcode == 0x06:
            value = self.read_byte()
            self.B = value
            return 2
        elif opcode == 0x07:
            flag = (self.A & 0x80) >> 7
            self.A = (self.A << 1) & 0xFF
            self.A  |= flag
            self.set_flag(7,0)
            self.set_flag(6,0)
            self.set_flag(5,0)
            self.set_flag(4, flag)
            return 1
        elif opcode == 0x0A:
            self.A = self.memory.read(self.get_bc())
            return 2
        elif opcode == 0x1A:
            self.A = self.memory.read(self.get_de())
            return 2
        elif opcode == 0x10:
            self.read_byte()
            self.stopped = True
            return 2
        elif opcode == 0x16:
            value = self.read_byte()
            self.D = value
            return 2
        elif opcode == 0x17:
            old = self.get_flag(4)
            flag = (self.A >> 7) & 0x1
            self.A =  (self.A << 1) & 0xFF
            self.A |= old
            self.set_flag(7, 0)
            self.set_flag(6, 0)
            self.set_flag(5, 0)
            self.set_flag(4, flag)
            return 1
        elif opcode == 0x18:
            self.s8_jump()
            return 3
        elif opcode == 0x26:
            value = self.read_byte()
            self.H = value
            return 2
        elif opcode == 0x36:
            self.memory.write(self.get_hl(), self.read_byte())
            return 3
        elif opcode == 0x37:
            self.set_flag(6, 0)
            self.set_flag(5, 0)
            self.set_flag(4, 1)
            return 1
        elif opcode ==  0x2F:
            self.A = (~self.A) & 0xFF
            self.set_flag(6, 1)
            self.set_flag(5, 1)
            return 1
        elif opcode == 0x27: 
            correction = 0 
        
            if self.get_flag(6) == 0: 
                if self.get_flag(5) == 1 or (self.A & 0x0F) > 9: 
                    correction |= 0x06 
                if self.get_flag(4) == 1 or self.A > 0x99: 
                    correction |= 0x60 
                    self.set_flag(4, 1) 
                self.A = (self.A + correction) & 0xFF 
            else: 
                if self.get_flag(5) == 1: 
                    correction |= 0x06 
                if self.get_flag(4) == 1: 
                    correction |= 0x60 
                self.A = (self.A - correction) & 0xFF 
            self.set_flag(7, self.A == 0) 
            self.set_flag(5, 0)
            return 1
        elif opcode == 0x28:
            if self.get_flag(7) == 1:
                self.s8_jump()
                return 3
            self.read_byte()
            return 2
        elif opcode == 0x3F:
            self.set_flag(6, 0)
            self.set_flag(5, 0)
            self.set_flag(4, (not self.get_flag(4)) )
            return 1
        elif opcode ==  0x38:
            if self.get_flag(4) == 1:
                self.s8_jump()
                return 3
            self.read_byte()
            return 2
        elif opcode == 0xC5: 
            self.push_word(self.get_bc()) 
            return 4 
        elif opcode == 0xD5: 
            self.push_word(self.get_de()) 
            return 4 
        elif opcode == 0xEA:
            address = self.read_word()
            self.memory.write(address, self.A)
            return 4
        elif opcode == 0xE5: 
            self.push_word(self.get_hl()) 
            return 4 
        elif opcode == 0xE0:
            offset = self.read_byte()
            self.memory.write(0xFF00 + offset, self.A)
            return 3
        elif opcode == 0xE2:
            self.memory.write(0xFF00 + self.C, self.A)
            return 2
        elif opcode == 0xE8:
            value = self.read_byte()

            if value >= 0x80:
                value -= 0x100

            old_sp = self.SP

            self.set_flag(7, 0)
            self.set_flag(6, 0)
            self.set_flag(5, ((old_sp & 0xF) + (value & 0xF)) > 0xF)
            self.set_flag(4, ((old_sp & 0xFF) + (value & 0xFF)) > 0xFF)

            self.SP = (old_sp + value) & 0xFFFF

            return 4
        elif opcode == 0xFA:
            address = self.read_word()
            self.A = self.memory.read(address)
            return 4
        elif opcode == 0xFB:
            self.ime = True
            return 1
        elif opcode == 0xF0:
            offset = self.read_byte()
            self.A = self.memory.read(0xFF00 + offset)
            return 3
        elif opcode == 0xF2:
            self.A = self.memory.read(0xFF00 + self.C)
            return 2
        elif opcode == 0xF3:
            self.ime = False
            return 1
        elif opcode == 0xF5: 
            self.push_word((self.A << 8) | self.F) 
            return 4
        elif opcode == 0xF8:
            value = self.read_byte()
            if value >= 0x80:
                value -= 0x100
            result = (self.SP + value) & 0xFFFF
            self.set_flag(7, 0)
            self.set_flag(6, 0)
            self.set_flag(5, ((self.SP & 0xF) + (value & 0xF)) > 0xF)
            self.set_flag(4, ((self.SP & 0xFF) + (value & 0xFF)) > 0xFF)
            self.set_hl(result)
            return 3
        elif opcode == 0xF9:
            self.SP = self.get_hl()
            return 2 
        elif opcode == 0xC1:
            self.set_bc(self.pop_word())
            return 3
        elif opcode == 0xD1:
            self.set_de(self.pop_word())
            return 3
        elif opcode == 0xE1:
            self.set_hl(self.pop_word())
            return 3
        elif opcode == 0xF1:
            value = self.pop_word()
            self.A = (value >> 8) & 0xFF
            self.F = value & 0xF0
            return 3
        elif opcode == 0xCD:
            address = self.read_word()
            self.call_op(address)
            return 6
        elif opcode == 0xC4:
            address = self.read_word()
            if self.get_flag(7) == 0:
                self.call_op(address)
                return 6
            return 3
        elif opcode == 0xC6:
            value = self.read_byte()
            self.add_op(value)
            return 2
        elif opcode == 0xCE:
            value = self.read_byte()
            self.adc_op(value)
            return 2
        elif opcode == 0xCC:
            address = self.read_word()
            if self.get_flag(7) == 1:
                self.call_op(address)
                return 6
            return 3
        elif opcode == 0xD6:
            value = self.read_byte()
            self.sub_op(value)
            return 2
        elif opcode == 0xDE:
            value = self.read_byte()
            self.subc_op(value)
            return 2
        elif opcode == 0xE6:
            value = self.read_byte()
            self.and_op(value)
            return 2
        elif opcode == 0xEE:
            value = self.read_byte()
            self.xor_op(value)
            return 2
        elif opcode == 0xF6:
            value = self.read_byte()
            self.or_op(value)
            return 2
        elif opcode == 0xFE:
            value = self.read_byte()
            self.cp_op(value)
            return 2
        elif opcode == 0xD4:
            address = self.read_word()
            if self.get_flag(4) == 0:
                self.call_op(address)
                return 6
            return 3
        elif opcode == 0xDC:
            address = self.read_word()
            if self.get_flag(4) == 1:
                self.call_op(address)
                return 6
            return 3
        elif opcode == 0xD9:
            self.PC = self.pop_word()
            self.ime = True
            return 4
        elif opcode == 0xC7:
            self.push_word(self.PC)
            self.PC = 0x00
            return 4
        elif opcode == 0xCF:
            self.push_word(self.PC)
            self.PC = 0x08
            return 4
        elif opcode == 0xDF:
            self.push_word(self.PC)
            self.PC = 0x18
            return 4
        elif opcode == 0xE7:
            self.push_word(self.PC)
            self.PC = 0x20
            return 4
        elif opcode == 0xEF:
            self.push_word(self.PC)
            self.PC = 0x28
            return 4
        elif opcode == 0xF7:
            self.push_word(self.PC)
            self.PC = 0x30
            return 4
        elif opcode == 0xFF:
            self.push_word(self.PC)
            self.PC = 0x38
            return 4
        elif opcode == 0xD7:
            self.push_word(self.PC)
            self.PC = 0x10
            return 4
        elif opcode == 0x76:
            self.halted = True
            return 1
            
        elif family == 0x40:
            dest = (opcode >> 3) & 0x07
            src = opcode & 0x07
            self.set_register(self.get_register(src), dest)
            if dest == 6 or src == 6:
                return 2
            else:
                return 1
        elif family == 0x80:
            operation = (opcode >> 3) & 0x07
            value = self.get_register(opcode & 0x07)
            if operation == 0:
                self.add_op(value)
            elif operation == 1:
                self.adc_op(value)
            elif operation == 2:
                self.sub_op(value)
            elif operation == 3:
                self.subc_op(value)
            elif operation == 4:
                self.and_op(value)
            elif operation == 5:
                self.xor_op(value)
            elif operation == 6:
                self.or_op(value)
            elif operation == 7:
                self.cp_op(value)
            if (opcode & 0x07) == 6:
                return 2
            else:
                return 1
        elif family == 0x00:
            if low4 == 0:
                if pair == 3:
                    if self.get_flag(4) == 0:
                        self.s8_jump()
                        return 3  
                else:
                    if self.get_flag(7) == 0:
                        self.s8_jump()
                        return 3  
                self.read_byte()
                return 2
            elif low4 == 1:
                self.set_pair(pair, self.read_word())
                return 3
            elif  low4 == 2:
                if pair in (0, 1):
                    address = self.get_pair(pair)
                    self.memory.write(address, self.A)
                else:
                    if pair == 2:
                        address = self.get_hl()
                        self.memory.write(address, self.A)
                        self.set_hl((address + 1) & 0xFFFF)
                    else:
                        address = self.get_hl()
                        self.memory.write(address, self.A)
                        self.set_hl((address - 1) & 0xFFFF)
                return 2
            elif low4 == 10:
                if pair in (0, 1):
                    address = self.get_pair(pair)
                    self.A = self.memory.read(address)
                else:
                    if pair == 2:
                        address = self.get_hl()
                        self.A = self.memory.read(address)
                        self.set_hl( (address + 1) & 0xFFFF)
                    else:
                        address = self.get_hl()
                        self.A = self.memory.read(address)
                        self.set_hl( (address - 1) & 0xFFFF)
                return 2
            elif low4 == 3:
                #INC 16 bit
                self.set_pair( pair, (self.get_pair(pair) + 1) & 0xFFFF )
                return 2
            elif low4 == 0xB:
                #DEC 16 bit
                self.set_pair( pair, (self.get_pair(pair) - 1) & 0xFFFF)
                return 2
            elif low4 == 8:
                upper = (self.SP >> 8) & 0xFF
                lower = self.SP & 0xFF
                address = self.read_word()
                self.memory.write(address, lower)
                self.memory.write(address + 1, upper)
                return 5
            elif low4 == 9:
                #ADD 16 bit
                result = self.get_pair(pair) + self.get_hl()
                
                self.set_flag(6, 0)
                self.set_flag(5, ( (self.get_pair(pair) & 0xFFF)+ (self.get_hl() & 0xFFF) > 0xFFF ) )
                self.set_flag(4, result > 0xFFFF)
                self.set_hl(result & 0xFFFF)
                return 2
            elif operation == 4:
                self.inc_op(reg)
                if reg == 6:
                    return 3
                return 1
            elif operation == 5:
                self.dec_op(reg)

                if reg == 6:
                    return 3
                return 1
        elif family == 0xC0:
            cb_opcode = self.read_byte()
            return self.execute_cb(cb_opcode)
            
        else:
            raise NotImplementedError(f"Unknown opcode: {hex(opcode)} at {hex(self.PC - 1)}")
            
    def execute_cb(self, opcode):
        group = (opcode >> 6) & 0x03
        operation = (opcode >> 3) & 0x07
        reg = opcode & 0x07
        value = self.get_register(reg)
        if group == 0:
            if operation == 0:
                carry = (value >> 7) & 1
                value = ( (value << 1) | carry) & 0xFF
                self.set_flag(7, value == 0)
                self.set_flag(6, 0) 
                self.set_flag(5, 0) 
                self.set_flag(4, carry)        
            elif operation == 1:
                carry = value & 1
                value = (value >> 1) | ( carry << 7)
                self.set_flag(7, value == 0) 
                self.set_flag(6, 0) 
                self.set_flag(5, 0) 
                self.set_flag(4, carry) 
            elif operation == 2: 
                old_carry = self.get_flag(4) 
                carry = (value >> 7) & 1 
                value = ((value << 1) | old_carry) & 0xFF 
                self.set_flag(7, value == 0)
                self.set_flag(6, 0) 
                self.set_flag(5, 0) 
                self.set_flag(4, carry)
            elif operation == 3: 
                old_carry = self.get_flag(4) 
                carry = value & 1 
                value = (value >> 1) | (old_carry << 7) 
                self.set_flag(7, value == 0) 
                self.set_flag(6, 0) 
                self.set_flag(5, 0) 
                self.set_flag(4, carry)
            elif operation == 4: 
                carry = (value >> 7) & 1 
                value = (value << 1) & 0xFF 
                self.set_flag(7, value == 0) 
                self.set_flag(6, 0) 
                self.set_flag(5, 0) 
                self.set_flag(4, carry) 
            elif operation == 5: 
                carry = value & 1 
                value = (value >> 1) | (value & 0x80) 
                self.set_flag(7, value == 0) 
                self.set_flag(6, 0) 
                self.set_flag(5, 0) 
                self.set_flag(4, carry) 
            elif operation == 6: 
                value = ( (value & 0x0F) << 4) | ( (value & 0xF0) >> 4) 
                self.set_flag(7, value == 0)
                self.set_flag(6, 0)
                self.set_flag(5, 0)
                self.set_flag(4, 0)
            elif operation == 7:
                carry = value & 1
                value = value >> 1
                self.set_flag(7, value == 0)
                self.set_flag(6, 0)
                self.set_flag(5, 0)
                self.set_flag(4, carry)
            self.set_register(value, reg)
            if reg == 6:
                return 4
            return 2
        elif group == 1:
            value = self.get_register(reg)
            bit = (opcode >> 3) & 0x07
            self.set_flag(7, ( (value >> bit) & 1 ) == 0)
            self.set_flag(6, 0)
            self.set_flag(5, 1)
            
            if reg == 6:
                return 4
            return 2
        elif group == 2:
            value = self.get_register(reg)
            bit = (opcode >> 3) & 0x07
            value &= ~(1 << bit )
            
            self.set_register(value, reg)
            
            if reg == 6:
                return 4
            return 2
        elif group == 3:
            value = self.get_register(reg)
            bit = (opcode >> 3) & 0x07
            value |= (1 << bit )
            
            self.set_register(value, reg)
            
            if reg == 6:
                return 4
            return 2
        else:
            print("Unknown opcode:", hex(opcode))
        
