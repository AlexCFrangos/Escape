import math
import random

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

#most low level points for representing a triangle
triangle_points = [
    [-50,-50,0],
    [-50,50,0],
    [50,-50,0]
]

class GameObject:
    #unused
    def __init__(self):
        pass

    #one time point update, without any camera-centric transformations
    def update_world_points(self):
        points = scale_points(self.points, self.scale)
        points = rotate_points(points, self.rotation)

        self.world_points = numpy.ascontiguousarray(
            numpy.asarray(points) +
            numpy.asarray(self.position))

        return self.world_points

    #run constantly to update position and rotation relative to camera
    def get_camera_points(self, camera):
        points = self.world_points - numpy.asarray(
            camera.position)

        points = -points

        points = rotate_camera(points, camera.rotation)
        points = clip_points(points, camera.near, camera.far)

        if points is None:
            return None

        return numpy.asarray(points)

    #collisions, slope handling
    def resolve_collision(self, target):
        #set false, will be set true if grounded later
        target.grounded = False

        #simple skip for far objects
        for obj in self.depth_buffer:
            if len(obj) == 4 and obj[2] > target.height:
                continue

        #get worldspace collision data
            if len(render_objects[obj[0]].world_points) == 3:
                distance, normal, top_point = dist_to_plane(
                    numpy.asarray(target.position, dtype=numpy.float64), numpy.asarray(render_objects[obj[0]].world_points, dtype=numpy.float64))
                
                if distance < 20:
                    if render_objects[obj[0]].activator == True:
                        return "Win"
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

    #applys movement, friction, velocities, etc. (for camera)
    def apply_physics(self, target):
        #desired friction
        if target.grounded:
            target.linear_damping = 0.1
        else:
            target.linear_damping = 0

        #adjust velocities and input prior to application
        result = self.resolve_collision(target)

        if result == "Win":
            return "Win"

        #add input to velcity, cap with increasing velocity
        target.velocity = numpy.add(target.velocity,
            numpy.subtract(target.move_direction,
            numpy.multiply(target.velocity, target.linear_damping))
        )

        #move target
        target.position = numpy.add(target.position, target.velocity)


        target.velocity[1] += self.gravity

        target.position[1] = max(target.position[1], 0)

        return None

#sets up triangles
class Plane(GameObject):
    def __init__(self, position, rotation, scale, color, subdivision=1, texture=None, layer=1, activator=False):
        self.position = position
        self.rotation = rotation
        self.scale = scale
        self.color = color
        self.texture = texture
        self.subdivision = subdivision
        self.layer = layer
        self.activator = activator

        self.world_points = None

        #forgot why i did this
        #just got carried away
        for x in range(subdivision):
            for y in range(subdivision):

                new_points1 = [[-50 + 100 * (x / subdivision), -50 + 100 * (y / subdivision), 0],
                              [-50 + 100 * ((x + 1) / subdivision), -50 + 100 * (y / subdivision), 0],
                              [-50 + 100 * (x / subdivision), -50 + 100 * ((y + 1) / subdivision), 0]]
                new_points2 = [[-50 + 100 * ((x + 1) / subdivision), -50 + 100 * (y / subdivision), 0],
                              [-50 + 100 * ((x + 1) / subdivision), -50 + 100 * ((y + 1) / subdivision), 0],
                              [-50 + 100 * (x / subdivision), -50 + 100 * ((y + 1) / subdivision), 0]]


                render_objects.append(
                    Triangle(position, rotation, scale, color,
                             points=new_points1, render=True, layer=layer, #highly descriptive, i know
                             activator=activator)
                )
                render_objects.append(    
                    Triangle(position, rotation, scale, color,
                             points=new_points2, render=True, layer=layer,
                             activator=activator)
                )

class Triangle(GameObject):
    def __init__(self, position, rotation, scale, color, texture=None, render=False, points=triangle_points, layer=1, activator=False):
        self.position = position
        self.rotation = rotation
        self.scale = scale
        self.color = color
        self.texture = texture
        self.points = points
        self.layer = layer
        self.activator = activator

        self.world_points = None

        if not render:
            render_objects.append(self)

#there was a texture at some point, but i scaled by the scope of the project
#oh well
class Texture(GameObject):
    def __init__(self, position, rotation, scale, color, texture=None, render=False, layer=1):
        self.position = position
        self.rotation = rotation
        self.scale = scale
        self.color = color
        self.texture = texture
        self.layer = layer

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
    def __init__(self, position, rotation, near, far, focal_length):
        self.position = position
        self.rotation = rotation
        self.near = near
        self.far = far
        self.focal_length = focal_length

        self.grounded = False
        self.jumping = False
        self.jump_power = 10
        self.width = 20
        self.height = 100
        self.x_input = 0
        self.z_input = 0
        self.move_speed = 1
        self.sensitivity = 0.1
        self.move_direction = [0, 0, 0]
        self.orientation_forward = [0, 0, 0]
        self.orientation_right = [0, 0, 0]
        self.velocity = [0, 0, 0]
        self.linear_damping = 0.1
        self.gravity = -0.5

        self.depth_buffer = [] 
        self.draw_order = []

    def handle_input(self, keys, mouse_pos, mouse_locked):
        ry = self.rotation[1] * (math.pi / 180)

        if mouse_locked:
            self.rotation[0] += mouse_pos[1] * self.sensitivity
            self.rotation[1] -= mouse_pos[0] * self.sensitivity
        self.rotation[0] = clamp(self.rotation[0], -89, 89)

        if keys[pygame.K_SPACE] == True and not self.jumping:
            self.jumping = True
            self.velocity[1] = self.jump_power

        if self.grounded:
            if keys[pygame.K_a] == True:
                self.x_input = 1
            elif keys[pygame.K_d] == True:
                self.x_input = -1
            else:
                self.x_input = 0

            if keys[pygame.K_w] == True: 
                self.z_input = 1
            elif keys[pygame.K_s] == True:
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

        #NUCLEAR EXCLUSION ZONE:
        if keys[pygame.K_j]:
            if self.gravity == -0.5:
                self.gravity = 0
            else: self. gravity = -0.5

#stores objects with the data for actually rendering them
render_objects = []

#for manually editng and inserting objects prior to rendering
setup_objects = [
    #floor/roof
    Plane((0,0,0), (90,0,0), (20,20,1), (0,125,0), layer=0),
    Plane((0,1000,0), (90,0,0), (20,20,1), (0,200,225), layer=0),

    #walls
    Plane((0,500,1000), (0,0,0), (20,10,1), (0,200,225), layer=0),
    Plane((1000,500,0), (0,90,0), (20,10,1), (0,200,225), layer=0),
    Plane((0,500,-1000), (0,0,0), (20,10,1), (0,200,225), layer=0),
    Plane((-1000,500,0), (0,90,0), (20,10,1), (0,200,225), layer=0),
]

#positions of the randomly generated planes (below)
plane_positions = [[0, 0]] #preload 0,0 to skip

#really crude random plane generation
#randomizes position, rotation, and rotation
#has an equally crude "cube" implementation for the target
for i in range(150):
    goal = False

    if i == 149:
        goal = True

    random_x = round(random.randint(-10, 10) * 100, -2)
    random_z = round(random.randint(-10, 10) * 100, -2)

    if [random_x, random_z] in plane_positions and not goal:
        continue

    plane_positions.append([random_x, random_z])

    random_rot = random.randint(0, 360)

    r_color = random.randint(150, 200)
    g_color = random.randint(150, 200)
    b_color = random.randint(150, 200)

    if not goal:
        setup_objects.append(
            Plane(
                (random_x,100,random_z),
                (0,random_rot,0),
                (2,2,1),
                (r_color,g_color,b_color)))
    else:
        setup_objects.append(
            Plane(
                (random_x,100,random_z+25),
                (0,0,0),
                (0.5,0.5,1),
                (255,255,255),
                activator=True))
        setup_objects.append(
            Plane(
                (random_x,100,random_z-25),
                (0,0,0),
                (0.5,0.5,1),
                (255,255,255),
                activator=True))
        setup_objects.append(
            Plane(
                (random_x+25,100,random_z),
                (0,90,0),
                (0.5,0.5,1),
                (255,255,255),
                activator=True))
        setup_objects.append(
            Plane(
                (random_x-25,100,random_z),
                (0,90,0),
                (0.5,0.5,1),
                (255,255,255),
                activator=True))
        setup_objects.append(
            Plane(
                (random_x,125,random_z),
                (90,0,0),
                (0.5,0.5,1),
                (255,255,255),
                activator=True))
        setup_objects.append(
            Plane(
                (random_x,75,random_z),
                (90,0,0),
                (0.5,0.5,1),
                (255,255,255),
                activator=True))