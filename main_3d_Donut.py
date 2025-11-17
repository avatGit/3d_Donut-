import math
import time
import sys

width = 80
height = 40
# Radius
R = 2
r = 1
#  Rotation angles
A = 0.0  # rotation around  X
B = 0.0  # rotation around Z

# Steps of angles (Resolution, for the rotation)
step_theta = 0.07
step_phi = 0.02

# Distance between the eye and the screen-- and Scale for the 3d -> 2d projection
K2 = 10
K1 = width * K2 * 3 / (8 * (R + r))
# Light: Light Vector , at top-Left
light_dir = (0, 1, -1)

# Contrôle Settings
y_scale = 0.5      # compensate vertical aspect of the terminal (0.4..0.6)
deltaA = 0.07        # increment A per frame
deltaB = 0.02     # increment B per frame
frame_sleep = 0.05   # secondes between frameees

# clean and place cursor at top-left
sys.stdout.write("\x1b[2J")   # clear screen
sys.stdout.write("\x1b[H")    # home
sys.stdout.flush()
# Hide the curseur
sys.stdout.write("\x1b[?25l")
sys.stdout.flush()


def rotate_point(x, y, z, A, B):
    cosA = math.cos(A)
    cosB = math.cos(B)
    sinA = math.sin(A)
    sinB = math.sin(B)
    # ROtation around X
    x_rotate1 = x
    y_rotate1 = y*cosA - (z * sinA)
    z_rotate1 = y*sinA + z*cosA
    # ROtation around Z
    x_rotate2 = x_rotate1*cosB - y_rotate1*sinB
    y_rotate2 = x_rotate1*sinB + y_rotate1*cosB
    z_rotate2 = z_rotate1
    return x_rotate2, y_rotate2, z_rotate2


def project_point(x, y, z, K1, K2, width, height):
    # K2 avoides the division by 0, manage  the "Light Depth"
    # With the Division, objects diminish as the distance grow
    z_inv = 1/(z+K2)
    xp = int(width/2 + K1*x*z_inv)  # width/2 to center horizontaly

    yp = int(height / 2 - K1 * z_inv * y * y_scale)
    return xp, yp, z_inv

""" To Normalize a vector allow to formalize the idea of "length".
It also allows to keep only the direction and sense and no longer worry about anything else (by dividing a vector by its norm)
Normalize = Shorten or lengthen the vector so that it has exactly length 1
https://chat.deepseek.com/share/vactd5kmd9vi4tdnjd for more
What we want to obtain: brightness = normal · light """


chars = ".,-~:;=!*#$C@0D>E"  # Dark -> Light


def normalize(v):
    x, y, z = v
    norm = math.sqrt(x**2 + y**2 + z**2)
    if norm == 0:
        return (0.0, 0.0, 0.0)
    return (x/norm, y/norm, z/norm)  


def rotate_normal(nx, ny, nz, A, B):
    return rotate_point(nx, ny, nz, A, B)


def compute_intensity(nx, ny, nz, light_dir):
    lx, ly, lz = light_dir
    nx, ny, nz = normalize((nx, ny, nz))
    lx, ly, lz = normalize((lx, ly, lz))
    dot = nx*lx + ny*ly + nz*lz
    #  Clamping Option, ensure that dot in [-1,1]
    if dot < -1:
        dot = -1
    if dot > 1:
        dot = 1
    # Intensity will be either 0, 0.5 or 1 (dark, dark grey, light)
    intensity = (dot + 1)/2.0
    return intensity


def intensity_to_char(intensity, chars=chars):
    N = len(chars)
    idx = int(intensity * (N - 1))
    if idx < 0:
        idx = 0
    if idx >= N:
        idx = N-1
    return chars[idx]


"""  Double loop θ/φ: theta goes from 0 to 360deg, it defines each frame 
At each value of phi we draw a point(x,y,z) in 3D, which will be project in 2d (x,y)"""


# Nombre de sections
n_theta = int((2*math.pi) / step_theta)
n_phi = int((2*math.pi) / step_phi)

# Pre-calculation of basic positions (variant B)
base_points = []  # list of tuples (x, y, z, nx, ny, nz)
# Number of sections
n_theta = int((2 * math.pi) / step_theta)
n_phi = int((2 * math.pi) / step_phi)

for i in range(n_theta):
    theta = i * step_theta
    cos_t = math.cos(theta)
    sin_t = math.sin(theta)
    for j in range(n_phi):
        phi = j * step_phi
        cos_p = math.cos(phi)
        sin_p = math.sin(phi)
        #  Total Radius
        circle = R + r * cos_p

        x = circle * cos_t
        y = circle * sin_t
        z = r * sin_p
        nx = cos_t * cos_p
        ny = sin_t * cos_p
        nz = sin_p
        base_points.append((x, y, z, nx, ny, nz))

 # Main Loop -- Let's spin it :-)
try:
    while True:
        # Initialization, prepare buffers per frame
        z_buffer = [0.0] * (width * height)
        output = [' '] * (width * height)

        #  browse the pre-calculated points
        for (x, y, z, nx, ny, nz) in base_points:
            x_rot, y_rot, z_rot = rotate_point(x, y, z, A, B)
            nx_rot, ny_rot, nz_rot = rotate_normal(nx, ny, nz, A, B)

            # skip if behind the camera
            if z_rot + K2 <= 0:
                continue

            xp, yp, inv_z = project_point(
                x_rot, y_rot, z_rot, K1, K2, width, height)

            # If the point is off-screen, we skip it.
            if xp < 0 or xp >= width or yp < 0 or yp >= height:
                continue

            idx = xp + yp * width
            if inv_z > z_buffer[idx]:
                intensity = compute_intensity(
                    nx_rot, ny_rot, nz_rot, light_dir)
                output[idx] = intensity_to_char(intensity)
                z_buffer[idx] = inv_z

        # construct the entire frame into a string
        lines = [''.join(output[row*width:(row+1)*width])
                 for row in range(height)]
        frame = '\n'.join(lines) + '\n'

        # repositioning cursor and writing the frame in one go
        sys.stdout.write("\x1b[H")
        sys.stdout.write(frame)
        sys.stdout.flush()

        # A/B update ONCE per frame
        A += deltaA
        B += deltaB

        time.sleep(frame_sleep)

except KeyboardInterrupt:
    pass
finally:
    # move the cursor up and make it reappear
    sys.stdout.write("\x1b[?25h")
    sys.stdout.flush()
    print("\nAnimation stoppée.")
