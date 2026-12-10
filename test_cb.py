from memory import Memory
memory = Memory()

memory.write(0xFF4F, 0)
memory.write(0x8000, 0x12)

memory.write(0xFF4F, 1)
memory.write(0x8000, 0x34)

print(hex(memory.read(0x8000)))

memory.write(0xFF4F, 0)
print(hex(memory.read(0x8000)))

memory.write(0xFF4F, 1)
print(hex(memory.read(0x8000)))

print(hex(memory.read(0xFF4F)))