import pygame

pygame.init()

SCREEN_W = 800
SCREEN_H = 600

screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
clock = pygame.time.Clock()
font = pygame.font.SysFont(None, 24)

# Pretend Game Boy tiles
TILE_SIZE = 64

# Visible "screen" area
CAMERA_W = 320
CAMERA_H = 256

# SCX
scroll_x = 0

# Fake world
ROWS = 4
COLS = 8

running = True

while running:

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    keys = pygame.key.get_pressed()

    if keys[pygame.K_RIGHT]:
        scroll_x += 1

    if keys[pygame.K_LEFT]:
        scroll_x -= 1

    screen.fill((40, 40, 40))

    # Draw world
    for row in range(ROWS):
        for col in range(COLS):

            x = 50 + col * TILE_SIZE - scroll_x
            y = 150 + row * TILE_SIZE

            color = (
                (col * 40) % 255,
                (row * 60) % 255,
                ((row + col) * 50) % 255
            )

            pygame.draw.rect(
                screen,
                color,
                (x, y, TILE_SIZE, TILE_SIZE)
            )

            pygame.draw.rect(
                screen,
                (255, 255, 255),
                (x, y, TILE_SIZE, TILE_SIZE),
                2
            )

            tile_num = row * COLS + col

            text = font.render(
                f"Tile {tile_num}",
                True,
                (255, 255, 255)
            )

            screen.blit(text, (x + 6, y + 20))

    # Draw camera (Game Boy screen)
    pygame.draw.rect(
        screen,
        (255, 0, 0),
        (50, 150, CAMERA_W, CAMERA_H),
        4
    )

    mouse_x, mouse_y = pygame.mouse.get_pos()

    if (
        50 <= mouse_x < 50 + CAMERA_W
        and
        150 <= mouse_y < 150 + CAMERA_H
    ):

        screen_x = mouse_x - 50
        screen_y = mouse_y - 150

        world_x = screen_x + scroll_x
        world_y = screen_y

        tile_x = world_x // TILE_SIZE
        tile_y = world_y // TILE_SIZE

        pixel_x_in_tile = world_x % TILE_SIZE
        pixel_y_in_tile = world_y % TILE_SIZE

        lines = [
            f"SCX: {scroll_x}",
            f"screen_x: {screen_x}",
            f"world_x: {world_x}",
            f"tile_x: {tile_x}",
            f"tile_y: {tile_y}",
            f"pixel_in_tile_x: {pixel_x_in_tile}",
            f"pixel_in_tile_y: {pixel_y_in_tile}",
        ]

        for i, text in enumerate(lines):
            img = font.render(text, True, (255, 255, 255))
            screen.blit(img, (450, 50 + i * 26))

    pygame.display.flip()
    clock.tick(60)

pygame.quit()