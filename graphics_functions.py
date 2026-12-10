import math

import numpy


def clamp(value, min, max):
    if value < min:
        return min
    elif value > max:
        return max
    else:
        return value

#linear algebra cross function, much faster than numpy's
def cross_vector(a, b):
    return numpy.array([a[1] * b[2] - a[2] * b[1],
                        a[2] * b[0] - a[0] * b[2],
                        a[0] * b[1] - a[1] * b[0]])

def rotate_points(points, rotation):
    
    rotated_points = []
    rx = rotation[0] * (math.pi / 180)
    ry = rotation[1] * (math.pi / 180)
    rz = rotation[2] * (math.pi / 180)
    
    for x, y, z in points:
        #rotate x
        x1 = x
        y1 = y * math.cos(rx) - z * math.sin(rx)
        z1 = y * math.sin(rx) + z * math.cos(rx)

        #rotate y
        x2 = z1 * math.sin(ry) + x1 * math.cos(ry)
        y2 = y1
        z2 = z1 * math.cos(ry) - x1 * math.sin(ry)

        #rotate z
        x3 = x2 * math.cos(rz) - y2 * math.sin(rz)
        y3 = x2 * math.sin(rz) + y2 * math.cos(rz)
        z3 = z2
        
        rotated_points.append([x3, y3, z3])
        
    return rotated_points

#specifically for rotating camera (different rotation order)
def rotate_camera(points, rotation):
    
    rotated_points = []
    rx = rotation[0] * (math.pi / 180)
    ry = rotation[1] * (math.pi / 180)
    rz = rotation[2] * (math.pi / 180)
    
    for x, y, z in points:
        #rotate y
        x1 = z * math.sin(ry) + x * math.cos(ry)
        y1 = y
        z1 = z * math.cos(ry) - x * math.sin(ry)

        #rotate x
        x2 = x1
        y2 = y1 * math.cos(rx) - z1 * math.sin(rx)
        z2 = y1 * math.sin(rx) + z1 * math.cos(rx)

        #rotate z
        x3 = x2 * math.cos(rz) - y2 * math.sin(rz)
        y3 = x2 * math.sin(rz) + y2 * math.cos(rz)
        z3 = z2
        
        rotated_points.append([x3, y3, z3])
        
    return rotated_points

def scale_points(points, scale):
    
    scaled_points = []
    sx, sy, sz = scale
    
    for point in points:
        x, y, z = point

        scaled_points.append(
            [
                x * sx,
                y * sy,
                z * sz
            ]
        )
        
    return scaled_points

#completely remove triangle, or add point to clip against near plane
def clip_points(points, near, far):
    clipped_points = []
    previous = points[-1]

    for current in points:
        if current[2] > far:
            return None
        
        current_clipped = current[2] < near
        previous_clipped = previous[2] < near

        #calculate intersection point if two points cross clipping distance
        if current_clipped != previous_clipped:

            interpolant = (near - previous[2]) / (current[2] - previous[2])

            intersection = [
                previous[0] + (current[0] - previous[0]) * interpolant,
                previous[1] + (current[1] - previous[1]) * interpolant,
                previous[2] + (current[2] - previous[2]) * interpolant
            ]

            clipped_points.append(intersection)

        if not current_clipped:
            clipped_points.append(current)

        previous = current

    return clipped_points

#convert 3d to 2d points
def project_points(points, focal_length, screen_size):
    
    flat_points = []
    for x, y, z in points:
        if z <= 0:
            return

        fx = focal_length * (x / z) + (screen_size[0] / 2)
        fy = focal_length * (y / z) + (screen_size[1] / 2)

        if fx > 100000 or fx < -100000 or fy > 100000 or fx < -100000:
            return

        flat_points.append([fx, fy])
    
    return flat_points

#closest point on the triangle respective to a given point
#long args list, just to avoid re-calculating thing
#only for dist_to_plane function, not 100% modular
def closest_point(point, p, a, b, c, cross_norm, cross_magnitude):
    cross_dist = numpy.dot(point - a, cross_norm) #perpendicular distance to the triangle
    projected_p = p - cross_dist * cross_norm

    u = numpy.dot(cross_vector(c - b, projected_p - b), cross_norm) / cross_magnitude
    v = numpy.dot(cross_vector(a - c, projected_p - c), cross_norm) / cross_magnitude
    w = 1 - u - v

    if u >= 0 and v >= 0 and w >= 0:
        return projected_p #closest point on the triangle, inside the bounds of the triangle
    else:
        #edges
        e1 = b - a
        e2 = c - b
        e3 = a - c

        #interpolants
        t1 = numpy.dot((p - a), e1) / numpy.dot(e1, e1)
        t2 = numpy.dot((p - b), e2) / numpy.dot(e2, e2)
        t3 = numpy.dot((p - c), e3) / numpy.dot(e3, e3)

        t1 = clamp(t1, 0, 1)
        t2 = clamp(t2, 0, 1)
        t3 = clamp(t3, 0, 1)

        points_on_edges = [a + t1 * e1, b + t2 * e2, c + t3 * e3]
        
        return min(points_on_edges, key=lambda point_on_edge: numpy.linalg.norm(point_on_edge - point))

#i swear i tried using trimesh but it was so slow
def dist_to_plane(target_point, triangle_points):
    p = target_point
    a, b, c = numpy.array(triangle_points)

    #basic direction and distnaces relative to triangle
    cross = cross_vector(b - a, c - a)
    cross_magnitude = numpy.linalg.norm(cross)
    cross_norm = cross / cross_magnitude #normalized perpendicular vector    

    #closest point on the triangle respective to a given point


    q = closest_point(p, p, a, b, c, cross_norm, cross_magnitude)
    distance = numpy.linalg.norm(q - p)

    if distance > 0:
        direction = (p - q) / distance
    else:
        direction = cross_norm if cross_norm[1] >= 0 else -cross_norm

    #limit steepness
    if abs(cross_norm[1]) > 0.7:
        triangle_height = a[1] - (cross_norm[0] * (p[0] - a[0]) + cross_norm[2] * (p[2] - a[2]))/cross_norm[1]

        #get closest point at 
        p_top = [p[0], triangle_height, p[2]]
        q_top = closest_point(p_top, p, a, b, c, cross_norm, cross_magnitude)
        top = [q_top[0], triangle_height, q_top[2]]
    else:
        top = [q[0], None, q[2]]

    return distance, direction, top
