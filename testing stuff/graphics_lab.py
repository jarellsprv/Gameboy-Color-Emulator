import pygame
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

tile2 = [
    [0, 0, 0, 0, 0, 0, 0, 0], 
   [0, 0, 1, 1, 1, 1, 0, 0], 
   [0, 1, 1, 2, 2, 1, 1, 0], 
   [0, 1, 2, 3, 3, 2, 1, 0], 
   [0, 1, 2, 3, 3, 2, 1, 0], 
   [0, 1, 1, 2, 2, 1, 1, 0], 
   [0, 0, 1, 1, 1, 1, 0, 0], 
   [0, 0, 0, 0, 0, 0, 0, 0] 
]
tile3 = [ 
  [0, 0, 0, 0, 0, 0, 0, 0], 
   [0, 0, 1, 1, 1, 1, 0, 0], 
   [0, 1, 1, 2, 2, 1, 1, 0], 
   [0, 1, 2, 3, 3, 2, 1, 0], 
   [0, 1, 2, 3, 3, 2, 1, 0], 
   [0, 1, 1, 2, 2, 1, 1, 0], 
   [0, 0, 1, 1, 1, 1, 0, 0], 
   [0, 0, 0, 0, 0, 0, 0, 0] 
]

colors = [
    (255, 255, 255),
    (170, 170, 170),
    (85,85, 85),
    (0,0,0)
]
 

tile_map = [0, 1, 2, 3]

def draw_tile(screen, tile_id, y, x):
    tile = None
    if tile_id == 0:
        tile = tile0
    elif tile_id == 1:
        tile = tile1
    elif tile_id == 2:
        tile = tile2
    elif tile_id == 3:
        tile = tile3
    if tile == None:
        return "Invalid tile id"
    for tile_y in range(8):
        for tile_x in range(8):
            color = colors[tile[tile_y][tile_x]]
            screen.set_at(
                (x + tile_x, y + tile_y),
                color
            )

def draw_tile_map(surface, tile_map, SCY, SCX):
    for tile_y in range(32):
        for tile_x in range(32):
            tile_id = tile_map[tile_y][tile_x]
            world_x = tile_x * 8
            world_y = tile_y * 8
            draw_tile(surface, tile_id, world_y - SCY, world_x - SCX)
            
pygame.init()            
world_surace = pygame.Surface((256, 256))
screen = pygame.Surface((160, 144))
clock = pygame.time.Clock()
running = True

SCX = 100
SCY = 100
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_UP:
                if (SCX >= 0 and SCX <= 96) and (SCY <= 0 and SCY >= 112):
                    SCY += 2
            if event.key == pygame.K_DOWN:
                if (SCX >= 0 and SCX <= 96) and (SCY <= 0 and SCY >= 112):
                    SCY -= 2
            if event.key == pygame.K_LEFT:
                if (SCX >= 0 and SCX <= 96) and (SCY <= 0 and SCY >= 112):
                    SCX -= 2
            if event.key == pygame.K_RIGHT:
                if (SCX >= 0 and SCX <= 96) and (SCY <= 0 and SCY >= 112):
                    SCX += 2
    draw_tile_map(screen, tile_map, SCY, SCX)                
    screen.fill((30,30,30 ))
    pygame.display.flip()                
    clock.tick(60)
                
            
pygame.quit()
