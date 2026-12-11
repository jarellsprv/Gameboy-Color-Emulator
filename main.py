
from memory import Memory
from cpu import CPU
from cartridge import Cartridge
from graphics import Graphics
import pygame

memory = Memory()
cartridge = Cartridge()
rom = cartridge.load("path to game")
memory.rom = rom[:0x8000]
cpu = CPU(memory)

pygame.init()
clock = pygame.time.Clock()
graphics = Graphics(memory)
screen = pygame.display.set_mode((480, 432))
gameboy_screen = pygame.Surface((160, 144))
graphics.surface = gameboy_screen

running = True

while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    keys = pygame.key.get_pressed()

    if keys[pygame.K_RIGHT]:
        graphics.SCX = (graphics.SCX + 2) & 0xFF
    if keys[pygame.K_LEFT]:
        graphics.SCX = (graphics.SCX - 2) & 0xFF
    if keys[pygame.K_DOWN]:
        graphics.SCY = (graphics.SCY + 2) & 0xFF
    if keys[pygame.K_UP]:
        graphics.SCY = (graphics.SCY - 2) & 0xFF

    gameboy_screen.fill((255, 255, 255))

    frame_cycles = 0

    while frame_cycles < 456 * 154:
        machine_cycles = cpu.step()
        cycles = machine_cycles * 4

        graphics.step(cycles)

        frame_cycles += cycles

    scaled = pygame.transform.scale(gameboy_screen, (480, 432))

    screen.fill((0, 0, 0))
    screen.blit(scaled, (0, 0))
    pygame.display.flip()

    clock.tick(60)

pygame.quit()
