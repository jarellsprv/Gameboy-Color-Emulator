from memory import Memory 
from cpu import CPU 
 
memory = Memory() 
cpu = CPU(memory) 
 
cpu.PC = 0x1234 
cpu.SP = 0xFFFE 
cpu.ime = True 
 
memory.write(0xFFFF, 0x04) 
memory.write(0xFF0F, 0x04) 
 
print("Before") 
print(hex(cpu.PC)) 
print(hex(cpu.SP)) 
print(cpu.ime) 
print(hex(memory.read(0xFF0F))) 
 
cycles = cpu.check_interrupts() 
 
print("After") 
print(hex(cpu.PC)) 
print(hex(cpu.SP)) 
print(cpu.ime) 
print(hex(memory.read(0xFF0F))) 
print(cycles) 