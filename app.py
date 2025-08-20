# app.py
import glfw
from OpenGL.GL import *
import numpy as np
import glm
from shader import Shader
from game_object import GameObject, Quad, Asteroid
from display import Display
from particle_system import ParticleSystem
import os
import random

class PlayerController:
    def __init__(self, ship: GameObject):
        self.ship: GameObject = ship
        self.is_left_clicking: bool = False
        self.is_right_clicking: bool = False
        self.is_pressing_w: bool = False
        self.is_pressing_s: bool = False
        self.is_pressing_a: bool = False
        self.is_pressing_d: bool = False
        self.is_pressing_q: bool = False
        self.is_pressing_e: bool = False
        self.is_pressing_space: bool = False  # Add spacebar flag

class GameState:
    def __init__(self, display, ship, player, shader):
        self.display: Display = display
        self.ship: GameObject = ship
        self.player: PlayerController = player
        self.shader: Shader = shader
        self.particle_system = ParticleSystem(max_particles=1000)
        self.delta_time = 0.0
        self.aspect_ratio = 1.0
        self.quad: Quad = Quad()
        # Initialize asteroids
        self.asteroids = []
        for _ in range(10):
            size_category = random.randint(0, 2)  # Small, medium, large
            self.asteroids.append(Asteroid(size_category, self.aspect_ratio))

    def update(self):
        rotation = self.ship.rotation + glm.pi()/2
        acceleration = 1.0
        rotation_speed = 4.0
        roll_speed = 4.0
        if self.player.is_pressing_w:
            self.ship.velocity += glm.vec2(glm.cos(rotation), glm.sin(rotation)) * acceleration * self.delta_time
        elif self.player.is_pressing_s:
            self.ship.velocity -= glm.vec2(glm.cos(rotation), glm.sin(rotation)) * acceleration * self.delta_time
        if self.player.is_pressing_a:
            self.ship.update_rotation(self.delta_time * rotation_speed)
        elif self.player.is_pressing_d:
            self.ship.update_rotation(-self.delta_time * rotation_speed)
        if self.player.is_pressing_q:
            self.ship.update_roll(self.delta_time * roll_speed)
        elif self.player.is_pressing_e:
            self.ship.update_roll(-self.delta_time * roll_speed)
        self.ship.update(self, self.aspect_ratio)
        self.particle_system.update(self, self.ship.position, self.ship.rotation, self.ship.velocity, self.ship.roll, self.ship.roll_axis)
        # Update asteroids
        for asteroid in self.asteroids:
            asteroid.update(self, self.aspect_ratio)

    def update_projection(self, width, height):
        self.aspect_ratio = width / height if height != 0 else 1.0
        proj = glm.perspective(glm.radians(45.0), self.aspect_ratio, 0.001, 10.0)
        view = glm.lookAt(
            glm.vec3(0.0, 0.0, 2.3),
            glm.vec3(0.0, 0.0, 0.0),
            glm.vec3(0.0, 1.0, 0.0)
        )
        self.proj_view = proj * view
        self.shader.bind()
        self.shader.set_uniform_mat4f("u_ProjView", self.proj_view)

def key_callback(window, key, scancode, action, mods):
    game_state = glfw.get_window_user_pointer(window)
    display: Display = game_state.display
    ship: GameObject = game_state.ship
    player: PlayerController = game_state.player
    if action == glfw.PRESS:
        if key == glfw.KEY_ESCAPE:
            glfw.set_window_should_close(display.get_window(), True)
        if key == glfw.KEY_F:
            display.toggle_fullscreen()
        elif key == glfw.KEY_1:
            display.set_mode(Display.Mode.WINDOWED)
        elif key == glfw.KEY_2:
            display.set_mode(Display.Mode.FULLSCREEN)
        elif key == glfw.KEY_3:
            display.set_mode(Display.Mode.WINDOWED_FULLSCREEN)
        elif key == glfw.KEY_R:
            display.set_resolution(1920, 1080)
        elif key == glfw.KEY_W:
            player.is_pressing_w = True
        elif key == glfw.KEY_S:
            player.is_pressing_s = True
        elif key == glfw.KEY_A:
            player.is_pressing_a = True
        elif key == glfw.KEY_D:
            player.is_pressing_d = True
        elif key == glfw.KEY_Q:
            player.is_pressing_q = True
        elif key == glfw.KEY_E:
            player.is_pressing_e = True
        elif key == glfw.KEY_SPACE:
            player.is_pressing_space = True  # Handle spacebar press
    elif action == glfw.RELEASE:
        if key == glfw.KEY_W:
            player.is_pressing_w = False
        elif key == glfw.KEY_S:
            player.is_pressing_s = False
        elif key == glfw.KEY_A:
            player.is_pressing_a = False
        elif key == glfw.KEY_D:
            player.is_pressing_d = False
        elif key == glfw.KEY_Q:
            player.is_pressing_q = False
        elif key == glfw.KEY_E:
            player.is_pressing_e = False
        elif key == glfw.KEY_SPACE:
            player.is_pressing_space = False  # Handle spacebar release

def framebuffer_size_callback(window, width, height):
    game_state: GameState = glfw.get_window_user_pointer(window)
    game_state.display.update_viewport(width, height)
    game_state.update_projection(width, height)

def main():
    # Initialize Display
    display: Display = Display(1920, 1080, "Game Objects", Display.Mode.WINDOWED)
    # Define Asteroids ship with 3D positions
    ship_positions = np.array([
        0.0,    0.075,  0.0,      # Nose (0)
       -0.05,  -0.05,   0.0,      # Bottom-left wing tip (1)
        0.05,  -0.05,   0.0,      # Bottom-right wing tip (2)
        0.0,   -0.025,  0.025,   # Top middle (back) (3)
        0.0,   -0.025, -0.025,   # Bottom middle (back) (4)
    ], dtype=np.float32)
    
    ship_indices = np.array([
        0, 3, 1, # top left face
        0, 2, 3, # top right face
        1, 3, 4, # back left face
        3, 2, 4, # back right face
        0, 1, 4, # bottom left face
        0, 4, 2, # bottom right face
    ], dtype=np.uint32)
    
    vertex_data = ship_positions
    
    # Create GameObjects
    ship = GameObject(vertex_data, ship_indices, use_texture=False)
    ship.set_position(0.0, 0.0)
    ship.velocity = glm.vec2(0.0, 0.0)
    player = PlayerController(ship)
    
    # Create shader with correct file names
    shader = Shader({
        "vertex": "./Shaders/shader.vert",
        "fragment": "./Shaders/shader.frag"
    })
    
    # Create GameState
    game_state = GameState(display, ship, player, shader)
    
    # Set key callback
    glfw.set_window_user_pointer(display.get_window(), game_state)
    glfw.set_key_callback(display.get_window(), key_callback)
    glfw.set_framebuffer_size_callback(display.get_window(), framebuffer_size_callback)
    
    # Enable alpha blending
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    
    # Enable depth testing for 3D
    glEnable(GL_DEPTH_TEST)
    glDepthFunc(GL_LESS)
    
    # Disable face culling for debugging
    glDisable(GL_CULL_FACE)
    
    # Set initial viewport and projection
    width, height = display.get_resolution()
    display.update_viewport(width, height)
    game_state.update_projection(width, height)
    
    last_time = glfw.get_time()
    
    # Main loop
    while not display.should_close():
        # Calculate delta time
        current_time = glfw.get_time()
        game_state.delta_time = current_time - last_time
        last_time = current_time
        
        # Update game state
        game_state.update()
        
        glBindFramebuffer(GL_FRAMEBUFFER, 0)
        glClearColor(0.1, 0.1, 0.1, 1.0)
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        glPolygonMode(GL_FRONT_AND_BACK, GL_FILL)
        game_state.shader.bind()
        ship.draw(game_state.shader, GL_TRIANGLES)
        # Draw asteroids
        for asteroid in game_state.asteroids:
            asteroid.draw(game_state.shader, GL_TRIANGLES)
        # Draw particles
        game_state.particle_system.draw(game_state.proj_view)
        glPolygonMode(GL_FRONT_AND_BACK, GL_FILL)
        
        error = glGetError()
        if error != GL_NO_ERROR:
            print(f"OpenGL Error after draw: {error}")
        
        display.swap_buffers()
        display.poll_events()
    
    # Explicit cleanup
    game_state.quad = None
    game_state.player = None
    game_state.ship = None
    game_state.asteroids = None
    game_state.particle_system = None
    del shader
    game_state.shader = None
    display.cleanup()
    game_state.display = None
    glfw.terminate()
    
    return 0

if __name__ == "__main__":
    main()