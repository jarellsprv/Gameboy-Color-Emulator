from memory import Memory
from cpu import CPU
from cartridge import Cartridge
from graphics import Graphics
import pygame

memory = Memory()

cartridge = Cartridge()
rom = cartridge.load("roms/Kirby's Dream Land 2 (USA, Europe) (SGB Enhanced).gb")
# keeps the whole cartridge (needed for bank switching) and works out if it is a Game Boy or Game Boy Color game
memory.load_rom(rom)
cpu = CPU(memory)

# enables LCD and sets a basic DMG background pallet.
memory.write(0xFF40, 0x91)
memory.write(0xFF47, 0xFC)
memory.write(0xFF48, 0xFF)
memory.write(0xFF49, 0xFF)

if memory.cgb_mode:
    # Game Boy Color post-boot-ROM register state (games check A == 0x11 to detect CGB)
    cpu.A = 0x11
    cpu.F = 0x80
    cpu.B = 0x00
    cpu.C = 0x00
    cpu.D = 0xFF
    cpu.E = 0x56
    cpu.H = 0x00
    cpu.L = 0x0D
else:
    # plain Game Boy post-boot-ROM register state
    cpu.A = 0x01
    cpu.F = 0xB0
    cpu.B = 0x00
    cpu.C = 0x13
    cpu.D = 0x00
    cpu.E = 0xD8
    cpu.H = 0x01
    cpu.L = 0x4D
cpu.SP = 0xFFFE

pygame.init()
clock = pygame.time.Clock()
font = pygame.font.SysFont("Arial", 20)
graphics = Graphics(memory)
screen = pygame.display.set_mode((480, 432))
gameboy_screen = pygame.Surface((160, 144))
graphics.surface = gameboy_screen

running = True
key_map = {
    pygame.K_RIGHT: "right",
    pygame.K_LEFT: "left",
    pygame.K_UP: "up",
    pygame.K_DOWN: "down",
    pygame.K_z: "a",
    pygame.K_x: "b",
    pygame.K_BACKSPACE: "select",
    pygame.K_RETURN: "start"
}
 
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type in (pygame.KEYDOWN, pygame.KEYUP):
            button = key_map.get(event.key)
            if button:
                memory.set_joypad_button(button, event.type == pygame.KEYDOWN)
    frame_cycles = 0
    while frame_cycles < 456 * 154:
        m = cpu.check_interrupts()          # service pending interrupts first
        if cpu.halted:
            if memory.IE & memory.IF & 0x1F:
                cpu.halted = False          # wake on any enabled pending interrupt
                m += 1
            else:
                # nothing to do until the next PPU/timer event: skip ahead to it
                dots = min(graphics.cycles_until_event(), memory.timer.cycles_until_tick())
                m += max(1, dots // 4)
        else:
            m += cpu.step()
        cycles = m * 4
 
        memory.timer.step(cycles)
        if memory.timer.interrupt:
            memory.timer.interrupt = False
            memory.IF |= 0x04
 
        graphics.step(cycles)
        frame_cycles += cycles
 
    scaled = pygame.transform.scale(gameboy_screen, (480, 432))
    screen.fill((0, 0, 0))
    screen.blit(scaled, (0, 0))
    fps = clock.get_fps()
    fps_text = font.render(f"FPS: {fps:.1f}", True, (255, 255, 255))
    screen.blit(fps_text, (5, 5))

    pygame.display.flip()
    clock.tick(60)
 

 
pygame.quit()