from memory import Memory

memory = Memory()

memory.write(0xD000, 0x11)
assert memory.read(0xD000) == 0x11

memory.write(0xFF70, 2)
assert memory.read(0xFF70) == 0xFA
assert memory.read(0xD000) == 0

memory.write(0xD000, 0x22)
assert memory.read(0xD000) == 0x22

memory.write(0xFF70, 1)
assert memory.read(0xD000) == 0x11

memory.write(0xC000, 0x33)
memory.write(0xFF70, 3)
assert memory.read(0xC000) == 0x33

memory.write(0xFF70, 0)
assert memory.read(0xFF70) == 0xF9
assert memory.read(0xD000) == 0x11

memory.write(0xF000, 0x44)
assert memory.read(0xD000) == 0x44

print("WRAM banking tests passed")