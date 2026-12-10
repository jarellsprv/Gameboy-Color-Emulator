import pygame, time


pygame.init()
screen = pygame.display.set_mode((800, 600))
clock = pygame.time.Clock()

running = True

gameboy_screen = pygame.Surface((160, 144))
gameboy_screen.fill((255, 255, 255))
scaled_screen = pygame.transform.scale(gameboy_screen, (480, 432))
framebuffer = [[0] * 160 for _ in range(144)]

for y in range(40, 80):
    for x in range(50, 110):
        framebuffer[y][x] = 3

colors = [
    (255, 255, 255),
    (170, 170, 170),
    (85,85, 85),
    (0,0,0)
]

tile0 = [
    [0, 0, 0, 0, 0, 0, 0, 0], 
   [0, 0, 1, 1, 1, 1, 0, 0], 
   [0, 1, 1, 2, 2, 1, 1, 0], 
   [0, 1, 2, 3, 3, 2, 1, 0], 
   [0, 1, 2, 3, 3, 2, 1, 0], 
   [0, 1, 1, 2, 2, 1, 1, 0], 
   [0, 0, 1, 1, 1, 1, 0, 0], 
   [0, 0, 0, 0, 0, 0, 0, 0] 
]
tile1 = [ 
  [0, 0, 0, 0, 0, 0, 0, 0], 
   [0, 0, 1, 1, 1, 1, 0, 0], 
   [0, 1, 1, 2, 2, 1, 1, 0], 
   [0, 1, 2, 3, 3, 2, 1, 0], 
   [0, 1, 2, 3, 3, 2, 1, 0], 
   [0, 1, 1, 2, 2, 1, 1, 0], 
   [0, 0, 1, 1, 1, 1, 0, 0], 
   [0, 0, 0, 0, 0, 0, 0, 0] 
] 

def draw_title(screen, tile, y, x):
    for tile_y in range(8):
        for tile_x in range(8):
            color = colors[tile[tile_y][tile_x]]
            screen.set_at(
                (x + tile_x, y + tile_y),
                color
            )



while running:
    GB_X = 100
    GB_Y = 100
    SCALE = 3
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
            
        if event.type == pygame.MOUSEBUTTONDOWN:
            mouse_x, mouse_y = pygame.mouse.get_pos()
            
            if (GB_X <= mouse_x and mouse_x < (GB_X + 160 * SCALE) and GB_Y <= mouse_y and mouse_y < (GB_Y + 144 * SCALE)):
                gb_x = (mouse_x - GB_X) // SCALE
                gb_y = (mouse_y - GB_Y) // SCALE
                framebuffer[gb_y][gb_x] = 3
        for y in range(144):
            for x in range(160):
                gameboy_screen.set_at((x, y), (colors[framebuffer[y][x]] ))
        scaled_screen = pygame.transform.scale(gameboy_screen, (480, 432))
        screen.fill((30, 30,30))
        screen.blit(scaled_screen, (GB_X, GB_Y))
                
                
    pygame.display.flip()       
    clock.tick(60)
        
pygame.quit()