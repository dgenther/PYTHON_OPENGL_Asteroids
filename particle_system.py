# particle_system.py
import numpy as np
from OpenGL.GL import *
import glm
from vertex_buffer import VertexBuffer
from vertex_array import VertexArray, VertexBufferLayout
from index_buffer import IndexBuffer
from shader import Shader
from renderer import gl_call
import random

class Particle:
    def __init__(self, position, velocity, color, size, lifetime, particle_type="thrust"):
        self.position = position  # glm.vec3
        self.velocity = velocity  # glm.vec3
        self.color = color       # glm.vec3
        self.size = size         # float
        self.lifetime = lifetime # float (seconds)
        self.age = 0.0           # float (seconds)
        self.particle_type = particle_type  # "thrust" or "laser"

    def update(self, delta_time):
        self.age += delta_time
        self.position += self.velocity * delta_time
        if self.particle_type == "thrust":
            # Thrust particles: fade color and size
            t = self.age / self.lifetime
            self.color = glm.mix(glm.vec3(1.0, 0.5, 0.0), glm.vec3(0.2, 0.1, 0.0), t)
            self.size = glm.mix(0.02, 0.0, t)
        else:
            # Laser particles: constant green color and size
            self.color = glm.vec3(0.0, 1.0, 0.0)  # Green
            self.size = 0.01  # Constant smaller size

    def is_alive(self):
        return self.age < self.lifetime

class ParticleSystem:
    def __init__(self, max_particles=1000):
        self.max_particles = max_particles
        self.particles = []
        self.last_spawn_time = 0.0
        self.spawn_interval = 1.0 / 200.0  # For thrust particles
        self.laser_cooldown_timer = 0.0  # Countdown timer for laser shots
        self.laser_cooldown_duration = 0.25  # Cooldown duration in seconds (configurable)
        self.was_pressing_space = False  # Track previous spacebar state for edge detection
        quad_vertices = np.array([
            -0.5, -0.5, 0.0,
            0.5, -0.5, 0.0,
            0.5,  0.5, 0.0,
            -0.5,  0.5, 0.0
        ], dtype=np.float32)
        quad_indices = np.array([0, 1, 2, 2, 3, 0], dtype=np.uint32)
        self.vbo = VertexBuffer(quad_vertices, quad_vertices.nbytes)
        self.ibo = IndexBuffer(quad_indices, len(quad_indices))
        self.vao = VertexArray()
        
        layout = VertexBufferLayout()
        layout.push_float(3)  # Position
        self.vao.add_buffer(self.vbo, layout)
        
        self.instance_data = np.zeros((max_particles, 7), dtype=np.float32)
        self.instance_vbo = VertexBuffer(None, max_particles * 7 * 4)
        glBindBuffer(GL_ARRAY_BUFFER, self.instance_vbo.renderer_id)
        glBufferData(GL_ARRAY_BUFFER, max_particles * 7 * 4, None, GL_DYNAMIC_DRAW)
        
        self.vao.bind()
        self.instance_vbo.bind()
        glEnableVertexAttribArray(1)
        glVertexAttribPointer(1, 3, GL_FLOAT, GL_FALSE, 7 * 4, ctypes.c_void_p(0))  # Instance position
        glVertexAttribDivisor(1, 1)
        glEnableVertexAttribArray(2)
        glVertexAttribPointer(2, 3, GL_FLOAT, GL_FALSE, 7 * 4, ctypes.c_void_p(3 * 4))  # Instance color
        glVertexAttribDivisor(2, 1)
        glEnableVertexAttribArray(3)
        glVertexAttribPointer(3, 1, GL_FLOAT, GL_FALSE, 7 * 4, ctypes.c_void_p(6 * 4))  # Instance size
        glVertexAttribDivisor(3, 1)
        glBindBuffer(GL_ARRAY_BUFFER, 0)
        self.vao.unbind()
        
        self.shader = Shader({
            "vertex": "./Shaders/particle.vert",
            "fragment": "./Shaders/particle.frag"
        })
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE)

    def __del__(self):
        self.vbo = None
        self.ibo = None
        self.vao = None
        self.instance_vbo = None
        self.shader = None

    def spawn_particle(self, ship_position, ship_rotation, ship_velocity, ship_roll, roll_axis):
        ship_vertices = np.array([
            [0.0, 0.075, 0.0],
            [-0.05, -0.05, 0.0],
            [0.05, -0.05, 0.0],
            [0.0, -0.025, 0.025],
            [0.0, -0.025, -0.025]
        ], dtype=np.float32)
        centroid = np.mean(ship_vertices, axis=0)
        back_midpoint = (ship_vertices[3] + ship_vertices[4]) / 2.0
        nose_pos = ship_vertices[0]
        nose_direction = glm.normalize(glm.vec3(nose_pos - centroid))
        yaw_matrix = glm.rotate(glm.mat4(1.0), ship_rotation, glm.vec3(0.0, 0.0, 1.0))
        roll_matrix = glm.rotate(glm.mat4(1.0), ship_roll, roll_axis)
        transform = yaw_matrix * roll_matrix
        back_midpoint_world = glm.vec3(transform * glm.vec4(back_midpoint - centroid, 1.0))
        emission_direction = glm.normalize(glm.vec3(transform * glm.vec4(-nose_direction, 0.0)))
        spawn_pos = ship_position + back_midpoint_world
        random_speed = random.uniform(0.1, 0.3)
        random_offset = glm.vec3(random.uniform(-0.05, 0.05), random.uniform(-0.05, 0.05), 0.0)
        particle_velocity = emission_direction * random_speed + glm.vec3(ship_velocity.x, ship_velocity.y, 0.0) + random_offset
        particle = Particle(
            position=spawn_pos,
            velocity=particle_velocity,
            color=glm.vec3(1.0, 0.5, 0.0),
            size=0.02,
            lifetime=1.0,
            particle_type="thrust"
        )
        if len(self.particles) < self.max_particles:
            self.particles.append(particle)

    def spawn_laser(self, ship_position, ship_rotation, ship_velocity, ship_roll, roll_axis):
        ship_vertices = np.array([
            [0.0, 0.075, 0.0],  # Nose (0)
            [-0.05, -0.05, 0.0],
            [0.05, -0.05, 0.0],
            [0.0, -0.025, 0.025],
            [0.0, -0.025, -0.025]
        ], dtype=np.float32)
        centroid = np.mean(ship_vertices, axis=0)
        nose_pos = ship_vertices[0]
        nose_direction = glm.normalize(glm.vec3(nose_pos - centroid))
        yaw_matrix = glm.rotate(glm.mat4(1.0), ship_rotation, glm.vec3(0.0, 0.0, 1.0))
        roll_matrix = glm.rotate(glm.mat4(1.0), ship_roll, roll_axis)
        transform = yaw_matrix * roll_matrix
        spawn_pos = ship_position + glm.vec3(transform * glm.vec4(nose_pos - centroid, 1.0))
        laser_direction = glm.normalize(glm.vec3(transform * glm.vec4(nose_direction, 0.0)))
        laser_speed = 2.0  # Faster than thrust particles
        laser_velocity = laser_direction * laser_speed + glm.vec3(ship_velocity.x, ship_velocity.y, 0.0)
        # print(f"Spawning laser at {spawn_pos}, velocity {laser_velocity}")
        particle = Particle(
            position=spawn_pos,
            velocity=laser_velocity,
            color=glm.vec3(0.0, 1.0, 0.0),  # Green
            size=0.01,  # Smaller size
            lifetime=2.0,  # Longer lifespan
            particle_type="laser"
        )
        if len(self.particles) < self.max_particles:
            self.particles.append(particle)

    def update(self, game_state, ship_position, ship_rotation, ship_velocity, ship_roll, roll_axis):
        # Spawn thrust particles
        if game_state.player.is_pressing_w:
            self.last_spawn_time += game_state.delta_time
            while self.last_spawn_time >= self.spawn_interval:
                self.spawn_particle(ship_position, ship_rotation, ship_velocity, ship_roll, roll_axis)
                self.last_spawn_time -= self.spawn_interval
        
        # Update laser cooldown timer (always count down)
        self.laser_cooldown_timer = max(0.0, self.laser_cooldown_timer - game_state.delta_time)
        
        # # Reset timer to cooldown duration on spacebar press (rising edge)
        # if game_state.player.is_pressing_space and not self.was_pressing_space:
        #     self.laser_cooldown_timer = self.laser_cooldown_duration
        
        # Spawn laser if timer is 0 and spacebar is pressed
        if game_state.player.is_pressing_space and self.laser_cooldown_timer <= 0.0:
            self.spawn_laser(ship_position, ship_rotation, ship_velocity, ship_roll, roll_axis)
            self.laser_cooldown_timer = self.laser_cooldown_duration  # Reset timer
        
        # Update previous spacebar state for edge detection
        self.was_pressing_space = game_state.player.is_pressing_space
        
        # Update particles
        self.particles = [p for p in self.particles if p.is_alive()]
        for particle in self.particles:
            particle.update(game_state.delta_time)
        if self.particles:
            instance_data = np.array([
                [p.position.x, p.position.y, p.position.z, p.color.r, p.color.g, p.color.b, p.size]
                for p in self.particles
            ], dtype=np.float32)
            self.instance_vbo.bind()
            glBufferSubData(GL_ARRAY_BUFFER, 0, instance_data.nbytes, instance_data)
            glBindBuffer(GL_ARRAY_BUFFER, 0)
            error = glGetError()
            if error != GL_NO_ERROR:
                print(f"OpenGL Error in ParticleSystem.update: {error}")

    def draw(self, proj_view):
        if not self.particles:
            return
        glDepthMask(GL_FALSE)
        self.shader.bind()
        self.shader.set_uniform_mat4f("u_ProjView", proj_view)
        self.vao.bind()
        self.ibo.bind()
        glDrawElementsInstanced(GL_TRIANGLES, self.ibo.get_count(), GL_UNSIGNED_INT, None, len(self.particles))
        glDepthMask(GL_TRUE)
        error = glGetError()
        if error != GL_NO_ERROR:
            print(f"OpenGL Error in ParticleSystem.draw: {error}")