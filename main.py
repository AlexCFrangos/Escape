"""
A game about escaping...
"""

import logging
import time

import numpy
import pygame

from graphics_functions import (
    project_points,
)
from objects import (
    Camera,
    render_objects,
)

pygame.init()

#system setup
screen_size = (750, 500)
target_fps = 60

print(pygame.display.get_desktop_sizes())

screen = pygame.display.set_mode(screen_size)
pygame.display.set_caption("Escape")
clock = pygame.time.Clock()

running = True

system_font = pygame.font.SysFont("Times New Roman", 12)

logger = logging.getLogger(__name__)
logging.basicConfig(
    filename="main_logfie.log",
    level=logging.INFO,
    format="%(asctime)s:%(levelname)s:%(message)s",
    filemode="w"
)

#rendering variables
gravity = -0.5
frame = 0
start_time = time.time()

mouse_locked = False

player_camera = Camera([0,500,0], [0,180,0], 10, 2500, 300)

def get_FPS():
    fps = int(frame / (time.time() - start_time))
    return fps

def render_object(objectID):
    obj = render_objects[objectID]
    color = obj.color
    transformed_points = obj.get_transformed_points(player_camera)
    obj.world_points = numpy.subtract(player_camera.position, transformed_points)
    camera_points = player_camera.get_camera_points(transformed_points)

    if not camera_points:
        return
    
    #project onto 2D screen
    flat_points = project_points(camera_points, player_camera.focal_length, screen_size)

    if not flat_points:
        return
    
    x_values = []
    y_values = []
    for point in flat_points:
        x_values.append(point[0])
        y_values.append(point[1])
            
    if not len(x_values) > 0:
        return

    z_values = []

    for point in camera_points:
        z_values.append(point[2])
    
    #populate debth buffer with current object's id and min, max, and average z values
    player_camera.depth_buffer[objectID] = [objectID, sum(z_values)/len(z_values), min(z_values), max(z_values)]

    if obj.__class__.__name__ == 'Texture':
        scale_factor = player_camera.focal_length / player_camera.depth_buffer[objectID][1]
        texture_scaled = pygame.transform.scale_by(obj.texture,
                                                (obj.scale[0] - 1 + scale_factor,
                                                obj.scale[1] - 1 + scale_factor))
        screen.blit(texture_scaled, (
            sum(x_values) / len(x_values) - texture_scaled.get_size()[0] / 2,
            sum(y_values) / len(y_values) - texture_scaled.get_size()[1] / 2)
        )

    elif not max(x_values) <= 0 and not min(x_values) >= screen_size[0]:
        pygame.draw.polygon(
            screen,
            color,
            tuple(flat_points),
            width=0
        )

def render_loop():
    #clear screen 
    screen.fill((30, 30, 30))


    visible_objects = []

    for i, obj in enumerate(render_objects):
        render_object(i)

        depth = player_camera.depth_buffer[i]

        if depth[1] is not None:
            visible_objects.append((
                obj.layer,
                -depth[1],
                i
            ))

    visible_objects.sort()
    
    player_camera.draw_order = list(player_camera.depth_buffer)

    player_camera.draw_order.sort(key = lambda obj: (render_objects[obj[0]].layer, -obj[1]))

    for obj in player_camera.draw_order:
        render_object(obj[0])

    #debug information
    screen.blit(system_font.render(f"FPS: {get_FPS()}", True, (255, 255, 255)), (20, 20))
    screen.blit(system_font.render(f"Frame: {frame}", True, (255, 255, 255)), (20, 40))
    screen.blit(system_font.render(f"Objects: {len(player_camera.depth_buffer)}", True, (255, 255, 255)), (20, 60))
    screen.blit(system_font.render(f"Position: {
        int(player_camera.position[0]),
        int(player_camera.position[1]),
        int(player_camera.position[2])
        }",
        True, (255, 255, 255)), (20, 80))

def initialize():
    for i in range(len(render_objects)):
        player_camera.depth_buffer.append([i, 100, 100, 100])
        render_object(i)

while running:
    if frame == 0:
        initialize()

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    player_camera.apply_physics(player_camera)

    render_loop()

    player_camera.handle_input(pygame.key.get_pressed(), pygame.mouse.get_rel(), mouse_locked)


    if pygame.key.get_pressed()[pygame.key.key_code('escape')] == True:
        mouse_locked = False
    if pygame.mouse.get_pressed(num_buttons=3)[0] == True:
        mouse_locked = True

    if mouse_locked:
        pygame.mouse.set_pos(screen_size[0]/2, screen_size[1]/2)
        pygame.event.set_grab(True)
        pygame.mouse.set_visible(False)
        pygame.mouse.set_relative_mode(True)
    else:
        pygame.event.set_grab(False)
        pygame.mouse.set_visible(True)
        pygame.mouse.set_relative_mode(False)

    pygame.display.flip()

    frame += 1

    clock.tick(target_fps)