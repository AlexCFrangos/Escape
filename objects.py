import math

import numpy
import pygame

from graphics_functions import (
    clamp,
    clip_points,
    dist_to_plane,
    rotate_camera,
    rotate_points,
    scale_points,
)

logo_image = pygame.image.load("logo.png")

class GameObject:
    #master init from a previous version, unused
    def __init__(self, type, position, rotation, scale, color, texture=None):
        self.type = type
        self.position = position
        self.rotation = rotation
        self.scale = scale
        self.color = color
        self.texture = texture
        self.points = None
        self.world_points = None

        if self.type == 'texture':
            render_objects.append(
                GameObject('render_texture', position, rotation, scale, color, texture)
            )
        if self.type == 'triangle':
            self.points = triangle_points
            self.type = 'render_triangle'
            render_objects.append(self)
        if self.type == 'plane':
            render_objects.append(
                GameObject('render_triangle', position, rotation, scale, color)
            )
            render_objects.append(    
            GameObject('render_triangle', position, rotation, -numpy.array(scale), color)
            )

        if self.type == 'render_triangle':
            self.points = triangle_points

        if self.type == 'render_texture':
            width, height = self.texture.get_size()
            self.points = [[width/2, height/2, 0],
                           [-width/2, height/2, 0],
                           [width/2, -height/2, 0],
                           [-width/2, -height/2, 0]
                        ]

    def get_transformed_points(self, camera):
        points = scale_points(self.points, self.scale)
        if self.__class__.__name__ == 'Texture':
            points = rotate_points(points, -numpy.array(camera.rotation))
        else:
            points = rotate_points(points, self.rotation)
        points = numpy.add(points, numpy.subtract(
        self.position, camera.position))

        return list(-numpy.array(points))
    def resolve_collision(self, target):
        #set false, will be set true if grounded later
        target.grounded = False

        #get worldspace collision data
        for obj in render_objects:
            if len(obj.world_points) == 3:
                distance, normal, top_point = dist_to_plane(target.position, obj.world_points)
                if distance < 20:
                    #scale shift from plane with proximity
                    penetration = 20 - distance
                    target.position = numpy.add(target.position, numpy.multiply(normal, penetration * 0.8))

                    #scale move input with movement towards plane
                    into_plane = numpy.dot(target.move_direction, normal)
                    if into_plane < 0:
                        target.move_direction = numpy.subtract(target.move_direction, numpy.multiply(normal, into_plane))

                    #scale velocity with movement towards plane
                    into_plane = numpy.dot(target.velocity, normal)
                    if into_plane < 0:
                        target.velocity = numpy.subtract(target.velocity, numpy.multiply(normal, into_plane))

                #maximum deviation from ground when moving down slop
                max_step = (target.velocity[0]**2 + target.velocity[2]**2)**0.5

                #ground check
                if top_point[1] is not None:
                    x_diff = abs(top_point[0] - target.position[0])
                    y_diff = target.position[1] - top_point[1] #height over object
                    z_diff = abs(top_point[2] - target.position[2])
                    if (x_diff <= target.width/2 and
                        z_diff <= target.width/2 and
                        0 <= y_diff <= target.height + max_step and
                        target.velocity[1] <= 0):
                        target.position[1] = top_point[1] + target.height #at eye level
                        target.velocity[1] = 0
                        target.grounded = True
                        target.jumping = False

    def apply_physics(self, target):
        #desired friction
        if target.grounded:
            target.linear_damping = 0.1
        else:
            target.linear_damping = 0

        #adjust velocities and input prior to application
        self.resolve_collision(target)

        #add input to velcity, cap with increasing velocity
        target.velocity = numpy.add(target.velocity,
            numpy.subtract(target.move_direction,
            numpy.multiply(target.velocity, target.linear_damping))
        )

        #move target
        target.position = numpy.add(target.position, target.velocity)


        target.velocity[1] += self.gravity

        target.position[1] = max(target.position[1], 0)

class Plane(GameObject):
    def __init__(self, position, rotation, scale, color, texture=None):
        self.position = position
        self.rotation = rotation
        self.scale = scale
        self.color = color
        self.texture = texture
        self.points = None
        self.world_points = None

        render_objects.append(
            Triangle(position, rotation, scale, color, render=True)
        )
        render_objects.append(    
            Triangle(position, rotation, -numpy.array(scale), color, render=True)
        )

class Triangle(GameObject):
    def __init__(self, position, rotation, scale, color, texture=None, render=False):
        self.position = position
        self.rotation = rotation
        self.scale = scale
        self.color = color
        self.texture = texture
        self.points = triangle_points
        self.world_points = None

        if not render:
            render_objects.append(self)

class Texture(GameObject):
    def __init__(self, position, rotation, scale, color, texture=None, render=False):
        self.position = position
        self.rotation = rotation
        self.scale = scale
        self.color = color
        self.texture = texture
        self.world_points = None

        width, height = self.texture.get_size()
        self.points = [[width/2, height/2, 0],
                           [-width/2, height/2, 0],
                           [width/2, -height/2, 0],
                           [-width/2, -height/2, 0]
                        ]
        if not render:
            render_objects.append(
                Texture(position, rotation, scale, color, texture, True)
            )

class Camera(GameObject):
    def __init__(self, position, rotation, clipping_distance, focal_length):
        self.position = position
        self.rotation = rotation
        self.clipping_distance = clipping_distance
        self.focal_length = focal_length
        self.grounded = False
        self.jumping = False
        self.jump_power = 5
        self.width = 20
        self.height = 100
        self.x_input = 0
        self.z_input = 0
        self.move_speed = 0.25
        self.sensitivity = 0.1
        self.move_direction = [0, 0, 0]
        self.orientation_forward = [0, 0, 0]
        self.orientation_right = [0, 0, 0]
        self.velocity = [0, 0, 0]
        self.linear_damping = 0.1
        self.gravity = -0.1

        self.depth_buffer = [] 
        self.draw_order = []

    def get_camera_points(self, points):
        points = rotate_camera(points, self.rotation)
        points = clip_points(points, self.clipping_distance)

        return points

    def handle_input(self, keys, mouse_pos, mouse_locked):
        ry = self.rotation[1] * (math.pi / 180)

        if mouse_locked:
            self.rotation[0] += mouse_pos[1] * self.sensitivity
            self.rotation[1] -= mouse_pos[0] * self.sensitivity
        self.rotation[0] = clamp(self.rotation[0], -89, 89)

        if keys[pygame.key.key_code('space')] == True and not self.jumping:
            self.jumping = True
            self.velocity[1] = self.jump_power

        if self.grounded:
            if keys[pygame.key.key_code('a')] == True:
                self.x_input = 1
            elif keys[pygame.key.key_code('d')] == True:
                self.x_input = -1
            else:
                self.x_input = 0

            if keys[pygame.key.key_code('w')] == True: 
                self.z_input = 1
            elif keys[pygame.key.key_code('s')] == True:
                self.z_input = -1
            else:
                self.z_input = 0
        else:
            self.x_input, self.z_input = 0, 0

        self.orientation_forward = [math.sin(ry), 0, -math.cos(ry) ]
        self.orientation_right = [math.cos(ry), 0, math.sin(ry)]

        raw_direction = numpy.add(
            numpy.multiply(self.orientation_forward, self.z_input),
            numpy.multiply(self.orientation_right, self.x_input)
        )

        if numpy.linalg.norm(raw_direction) != 0:
            self.move_direction = (raw_direction * self.move_speed) / numpy.linalg.norm(raw_direction)
        else:
            self.move_direction = raw_direction * self.move_speed

class Interface:
    pass

triangle_points = [
    [-50,-50,0],
    [-50,50,0],
    [50,-50,0]
]

cube_points = [
    [-50,-50,50],
    [50,-50,50],
    [50,50,50],
    [-50,50,50],
    [-50,-50,150],
    [50,-50,150],
    [50,50,150],
    [-50,50,150]
    ]
    
plane_points = [
    [-50,-50,0],
    [50,-50,0],
    [50,50,0],
    [-50,50,0]
]

render_objects = []

setup_objects = [
    Plane((0,0,0), (90,0,0), (20,20,1), (155,155,155)),

    Triangle((0,100,1000), (45,0,0), (1,1,1), (155,155,155)),
    Triangle((100,100,1000), (0,45,0), (1,1,1), (155,155,155)),
    Triangle((200,100,1000), (0,0,45), (1,1,1), (155,155,155)),

    Plane((0,50,250), (0,0,0), (1,1,1), (155,0,0)),
    Plane((100,50,250), (0,0,0), (1,1,1), (0,155,0)),
    Plane((200,50,250), (0,0,0), (1,1,1), (0,0,155)),
    Plane((0,50,500), (0,0,0), (1,1,1), (65,50,0)),
    Plane((100,50,500), (0,0,0), (1,1,1), (50,175,80)),
    Plane((200,50,500), (0,0,0), (1,1,1), (0,100,200)),
    Plane((0,50,750), (0,0,0), (1,1,1), (155,155,155)),
    Plane((100,50,750), (0,0,0), (1,1,1), (155,155,155)),
    Plane((200,50,750), (0,0,0), (1,1,1), (155,155,155)),

    Plane((0,350,-1000), (-45,0,0), (10,10,1), (100,155,155)),

    Texture((0,0,1500), (0,0,0), (1,1,1), (155,155,155), logo_image),
]