# game_object.py
from OpenGL.GL import *
import numpy as np
from PIL import Image
import os
from renderer import gl_call
from vertex_buffer import VertexBuffer
from index_buffer import IndexBuffer
from vertex_array import VertexArray, VertexBufferLayout
from shader import Shader
import glm
import ctypes
import random

class GameObject:
    def __init__(self, vertex_data, indices, use_texture=False, texture_path=""):
        self.vertex_data = np.array(vertex_data, dtype=np.float32)
        self.indices = np.array(indices, dtype=np.uint32)
        self.use_texture = use_texture
        self.texture_path = texture_path
        self.position = glm.vec3(0.0, 0.0, 0.0)
        self.velocity = glm.vec2(0.0, 0.0)
        self.rotation = 0.0
        self.roll = 0.0
        self.texture_id = 0
        # Compute centroid and roll axis based on vertex format
        if self.use_texture:
            # 5 floats per vertex: x, y, z, u, v
            num_vertices = self.vertex_data.size // 5
            positions = self.vertex_data.reshape(num_vertices, 5)[:, :3]
        else:
            # 3 floats per vertex: x, y, z
            num_vertices = self.vertex_data.size // 3
            positions = self.vertex_data.reshape(num_vertices, 3)
        
        # Compute centroid of positions
        centroid = np.mean(positions, axis=0)
        # Center vertices by subtracting centroid from position components
        positions -= centroid
        
        if self.use_texture:
            # Reconstruct vertex_data with centered positions and original texture coordinates
            self.vertex_data = np.hstack((positions, self.vertex_data.reshape(num_vertices, 5)[:, 3:])).flatten().astype(np.float32)
        else:
            # Use centered positions directly
            self.vertex_data = positions.flatten().astype(np.float32)
        
        # Define roll axis: vector from centroid (now 0,0,0) to nose (first vertex)
        nose_position = glm.vec3(self.vertex_data[0], self.vertex_data[1], self.vertex_data[2])
        self.roll_axis = glm.normalize(nose_position) if glm.length(nose_position) > 0 else glm.vec3(0.0, 1.0, 0.0)
        
        # Compute triangle normals
        self.triangle_normals = []
        for i in range(0, len(self.indices), 3):
            v0 = self.indices[i]
            v1 = self.indices[i + 1]
            v2 = self.indices[i + 2]
            p0 = glm.vec3(positions[v0])
            p1 = glm.vec3(positions[v1])
            p2 = glm.vec3(positions[v2])
            edge1 = p1 - p0
            edge2 = p2 - p0
            normal = glm.normalize(glm.cross(edge1, edge2))
            self.triangle_normals.append(normal)
        
        self.vbo = VertexBuffer(self.vertex_data, self.vertex_data.nbytes)
        self.ibo = IndexBuffer(self.indices, len(self.indices))
        self.vao = VertexArray()
        self._setup_buffers()
        
        if self.use_texture and self.texture_path:
            self._load_texture()
    
    def _setup_buffers(self):
        layout = VertexBufferLayout()
        layout.push_float(3)  # 3D positions
        if self.use_texture:
            layout.push_float(2)  # Texture coordinates
        self.vao.add_buffer(self.vbo, layout)
        gl_call(glVertexAttribPointer, 0, 3, GL_FLOAT, GL_FALSE, 12, ctypes.c_void_p(0))
        if self.use_texture:
            gl_call(glVertexAttribPointer, 1, 2, GL_FLOAT, GL_FALSE, 12, ctypes.c_void_p(12))
        else:
            gl_call(glDisableVertexAttribArray, 1)
    
    def _load_texture(self):
        full_path = os.path.join(os.getcwd(), self.texture_path.lstrip("/"))
        try:
            img = Image.open(full_path)
            img = img.transpose(Image.FLIP_TOP_BOTTOM)
            img_data = np.array(img, dtype=np.uint8)
            width, height = img.size
            channels = 4 if img.mode == "RGBA" else 3
            
            self.texture_id = gl_call(glGenTextures, 1)
            gl_call(glBindTexture, GL_TEXTURE_2D, self.texture_id)
            format = GL_RGBA if channels == 4 else GL_RGB
            gl_call(glTexImage2D, GL_TEXTURE_2D, 0, format, width, height, 0, format, GL_UNSIGNED_BYTE, img_data)
            gl_call(glTexParameteri, GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
            gl_call(glTexParameteri, GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
            gl_call(glBindTexture, GL_TEXTURE_2D, 0)
        except Exception as e:
            print(f"Failed to load texture: {full_path} - Reason: {e}")
            self.use_texture = False
    
    def __del__(self):
        if self.use_texture and self.texture_id != 0 and glGetError is not None:
            try:
                gl_call(glDeleteTextures, 1, (ctypes.c_uint * 1)(self.texture_id))
            except:
                pass
        if hasattr(self, 'vbo') and self.vbo:
            self.vbo = None
        if hasattr(self, 'ibo') and self.ibo:
            self.ibo = None
        if hasattr(self, 'vao') and self.vao:
            self.vao = None
    
    def update_roll(self, delta_roll):
        self.roll += delta_roll
        if self.roll >= 2.0 * 3.141592654:
            self.roll -= 2.0 * 3.141592654
        elif self.roll < 0:
            self.roll += 2.0 * 3.141592654
    
    def draw(self, shader: Shader, draw_type):
        shader.bind()
        self.vao.bind()
        self.ibo.bind()
        
        # Compute the current roll axis by applying yaw rotation to the initial roll_axis
        yaw_matrix = glm.rotate(glm.mat4(1.0), self.rotation, glm.vec3(0.0, 0.0, 1.0))
        current_roll_axis = glm.normalize(glm.vec3(yaw_matrix * glm.vec4(self.roll_axis, 0.0)))
        
        # Build model matrix: translation -> roll (around current_roll_axis) -> yaw
        model = glm.translate(glm.mat4(1.0), self.position)
        model = glm.rotate(model, self.roll, current_roll_axis)
        model = glm.rotate(model, self.rotation, glm.vec3(0.0, 0.0, 1.0))
        
        # Compute normal matrix for transforming triangle normals
        rotation_matrix = glm.rotate(glm.mat4(1.0), self.rotation, glm.vec3(0.0, 0.0, 1.0))
        rotation_matrix = glm.rotate(rotation_matrix, self.roll, current_roll_axis)
        normal_matrix = glm.mat3(glm.transpose(glm.inverse(rotation_matrix)))
        
        shader.set_uniform_mat4f("u_Model", model)
        shader.set_uniform_1i("u_IsAsteroid", 0)  # Default: not an asteroid
        
        if self.use_texture and self.texture_id != 0:
            gl_call(glBindTexture, GL_TEXTURE_2D, self.texture_id)
            shader.set_uniform_1i("u_UseTexture", 1)
            gl_call(glDrawElements, draw_type, self.ibo.get_count(), GL_UNSIGNED_INT, None)
        else:
            shader.set_uniform_1i("u_UseTexture", 0)
            # Set light direction (from camera to origin, along negative Z-axis)
            light_dir = glm.normalize(glm.vec3(0.0, 0.0, 1.0))
            shader.set_uniform_3f("u_LightDir", light_dir.x, light_dir.y, light_dir.z)
            # Draw each triangle with its normal
            for i in range(0, len(self.indices), 3):
                shader.set_uniform_1i("u_TriangleIndex", i // 3)
                normal = glm.normalize(normal_matrix * self.triangle_normals[i // 3])
                shader.set_uniform_3f("u_TriangleNormal", normal.x, normal.y, normal.z)
                gl_call(glDrawElements, draw_type, 3, GL_UNSIGNED_INT, ctypes.c_void_p(i * 4))
    
    def set_position(self, x, y):
        self.position = glm.vec3(x, y, 0.0)
    
    def set_rotation(self, rotation):
        self.rotation = rotation
    
    def update(self, game_state, aspect_ratio):
        self.position.xy += self.velocity * game_state.delta_time
        self.position.x = ((self.position.x + aspect_ratio) % (2.0 * aspect_ratio)) - aspect_ratio
        self.position.y = ((self.position.y + 1.0) % 2.0) - 1.0
    
    def update_rotation(self, delta_rotation):
        self.rotation += delta_rotation
        if self.rotation >= 2.0 * 3.141592654:
            self.rotation -= 2.0 * 3.141592654
        elif self.rotation < 0:
            self.rotation += 2.0 * 3.141592654

class Quad(GameObject):
    def __init__(self):
        positions = np.array([
            -1.0, -1.0, 0.0, 0.0, 0.0,  # Bottom-left
             1.0, -1.0, 0.0, 1.0, 0.0,  # Bottom-right
             1.0,  1.0, 0.0, 1.0, 1.0,  # Top-right
            -1.0,  1.0, 0.0, 0.0, 1.0   # Top-left
        ], dtype=np.float32)
        indices = np.array([0, 1, 2, 2, 3, 0], dtype=np.uint32)
        super().__init__(positions, indices, use_texture=True)

# game_object.py
# ... (GameObject and Quad classes unchanged, as provided previously) ...

class Asteroid(GameObject):
    def __init__(self, size_category, aspect_ratio):
        # Size categories: small (0), medium (1), large (2)
        size_params = [
            (0.05, 0.025),  # Small: radius=0.1, stddev=0.025
            (0.10, 0.05),   # Medium: radius=0.2, stddev=0.05
            (0.15, 0.075)   # Large: radius=0.3, stddev=0.075
        ]
        base_radius, radius_stddev = size_params[size_category]
        
        # Generate vertices for a 3D spheroid with 8 latitude lines and 12 longitude lines
        num_latitudes = 6  # Excluding poles
        num_longitudes = 6
        vertices = []
        
        # Add north pole (theta = 0)
        radius = np.random.normal(base_radius, radius_stddev)
        radius = max(radius, base_radius * 0.75)  # Ensure minimum radius is 75% of base
        radius = min(radius, base_radius * 1.25)  # Cap at 125% of base
        vertices.append([0.0, 0.0, radius])  # North pole (index 0)
        
        # Generate vertices for latitude and longitude grid
        # Start from northernmost latitude (near θ = π/2) and move downward to southernmost (near θ = -π/2)
        for i in range(num_latitudes):  # i from 0 to num_latitudes-1
            theta = np.pi / 2 - np.pi * (i / num_latitudes)  # From π/2 to -π/2
            offset = 0.0 if i % 2 == 0 else np.pi * (1 / num_longitudes)
            for j in range(num_longitudes):
                phi = 2 * np.pi * (j / num_longitudes) + offset  # From 0 to 2π + slight twist
                # Generate radius with Gaussian noise
                radius = np.random.normal(base_radius, radius_stddev)
                radius = max(radius, base_radius * 0.75)  # Ensure minimum radius
                radius = min(radius, base_radius * 1.25)  # Cap maximum radius
                # Spherical to Cartesian coordinates
                x = radius * np.cos(theta) * np.cos(phi)
                y = radius * np.cos(theta) * np.sin(phi)
                z = radius * np.sin(theta)
                vertices.append([x, y, z])
        
        # Add south pole (theta = π)
        radius = np.random.normal(base_radius, radius_stddev)
        radius = max(radius, base_radius * 0.5)  # Ensure minimum radius
        radius = min(radius, base_radius * 1.5)  # Cap maximum radius
        vertices.append([0.0, 0.0, -radius])  # South pole (index num_latitudes * num_longitudes + 1)
        
        vertices = np.array(vertices, dtype=np.float32)
        
        # Debug: Check for vertices at origin
        for idx, vertex in enumerate(vertices):
            if np.allclose(vertex, [0.0, 0.0, 0.0], atol=1e-5):
                print(f"Warning: Vertex {idx} at origin: {vertex}")

        # Generate indices for triangulation
        indices = []
        # Connect north pole to top latitude ring (vertices 1 to 6)
        for j in range(num_longitudes):
            j_next = (j + 1) % num_longitudes
            indices.extend([0, j + 1, j_next + 1])  # Counter-clockwise

        # Connect latitude rings to form quads (split into triangles)
        for i in range(num_latitudes - 1):  # Connect latitude i to i+1
            for j in range(num_longitudes):
                j_next = (j + 1) % num_longitudes
                # First triangle of quad (counter-clockwise)
                v0 = i * num_longitudes + j + 1
                v1 = i * num_longitudes + j_next + 1
                v2 = (i + 1) * num_longitudes + j + 1
                indices.extend([v0, v1, v2])
                # Second triangle of quad (counter-clockwise)
                v3 = (i + 1) * num_longitudes + j_next + 1
                indices.extend([v2, v1, v3])
        
        # Connect bottom latitude ring to south pole
        south_pole_idx = num_latitudes * num_longitudes + 1
        for j in range(num_longitudes):
            j_next = (j + 1) % num_longitudes
            v0 = south_pole_idx
            v1 = (num_latitudes - 1) * num_longitudes + j + 1
            v2 = (num_latitudes - 1) * num_longitudes + j_next + 1
            indices.extend([v0, v1, v2])  # Counter-clockwise
        
        indices = np.array(indices, dtype=np.uint32)
        
        # Debug: Check for degenerate triangles
        for i in range(0, len(indices), 3):
            v0, v1, v2 = indices[i:i+3]
            p0, p1, p2 = vertices[v0], vertices[v1], vertices[v2]
            print(f"{v0, v1, v2}: {p0}, {p1}, {p2}")
            if np.allclose(p0, p1, atol=1e-5) or np.allclose(p1, p2, atol=1e-5) or np.allclose(p0, p2, atol=1e-5):
                print(f"Warning: Degenerate triangle at indices {v0, v1, v2}: {p0}, {p1}, {p2}")
        
        # Initialize GameObject with no texture
        super().__init__(vertices.flatten(), indices, use_texture=False)
        
        # Set random position within screen bounds
        self.set_position(
            random.uniform(-aspect_ratio, aspect_ratio),
            random.uniform(-1.0, 1.0)
        )
        
        # Set random velocity (magnitude between 0.05 and 0.15)
        speed = random.uniform(0.05, 0.15)
        angle = random.uniform(0, 2 * np.pi)
        self.velocity = glm.vec2(np.cos(angle) * speed, np.sin(angle) * speed)
        
        # Set random rotations and angular velocities for x, y, z axes
        self.rotation_x = random.uniform(0, 2 * np.pi)
        self.rotation_y = random.uniform(0, 2 * np.pi)
        self.rotation_z = random.uniform(0, 2 * np.pi)
        self.angular_velocity_x = random.uniform(-0.5, 0.5)  # Radians per second
        self.angular_velocity_y = random.uniform(-0.5, 0.5)  # Radians per second
        self.angular_velocity_z = random.uniform(-0.5, 0.5)  # Radians per second
    
    def update(self, game_state, aspect_ratio):
        # Update position with velocity
        self.position.xy += self.velocity * game_state.delta_time
        # Wrap around screen
        self.position.x = ((self.position.x + aspect_ratio) % (2.0 * aspect_ratio)) - aspect_ratio
        self.position.y = ((self.position.y + 1.0) % 2.0) - 1.0
        # Update rotations for all axes
        self.rotation_x += self.angular_velocity_x * game_state.delta_time
        self.rotation_y += self.angular_velocity_y * game_state.delta_time
        self.rotation_z += self.angular_velocity_z * game_state.delta_time
        # Keep rotations in [0, 2π)
        if self.rotation_x >= 2.0 * np.pi:
            self.rotation_x -= 2.0 * np.pi
        elif self.rotation_x < 0:
            self.rotation_x += 2.0 * np.pi
        if self.rotation_y >= 2.0 * np.pi:
            self.rotation_y -= 2.0 * np.pi
        elif self.rotation_y < 0:
            self.rotation_y += 2.0 * np.pi
        if self.rotation_z >= 2.0 * np.pi:
            self.rotation_z -= 2.0 * np.pi
        elif self.rotation_z < 0:
            self.rotation_z += 2.0 * np.pi
    
    def draw(self, shader: Shader, draw_type):
        shader.bind()
        self.vao.bind()
        self.ibo.bind()
        
        # Build model matrix: translation -> rotate x -> rotate y -> rotate z
        model = glm.translate(glm.mat4(1.0), self.position)
        model = glm.rotate(model, self.rotation_x, glm.vec3(1.0, 0.0, 0.0))
        model = glm.rotate(model, self.rotation_y, glm.vec3(0.0, 1.0, 0.0))
        model = glm.rotate(model, self.rotation_z, glm.vec3(0.0, 0.0, 1.0))
        
        # Compute normal matrix for transforming triangle normals
        rotation_matrix = glm.mat4(1.0)
        rotation_matrix = glm.rotate(rotation_matrix, self.rotation_x, glm.vec3(1.0, 0.0, 0.0))
        rotation_matrix = glm.rotate(rotation_matrix, self.rotation_y, glm.vec3(0.0, 1.0, 0.0))
        rotation_matrix = glm.rotate(rotation_matrix, self.rotation_z, glm.vec3(0.0, 0.0, 1.0))
        normal_matrix = glm.mat3(glm.transpose(glm.inverse(rotation_matrix)))
        
        shader.set_uniform_mat4f("u_Model", model)
        shader.set_uniform_1i("u_IsAsteroid", 1)  # Set asteroid flag
        
        if self.use_texture and self.texture_id != 0:
            gl_call(glBindTexture, GL_TEXTURE_2D, self.texture_id)
            shader.set_uniform_1i("u_UseTexture", 1)
            gl_call(glDrawElements, draw_type, self.ibo.get_count(), GL_UNSIGNED_INT, None)
        else:
            shader.set_uniform_1i("u_UseTexture", 0)
            # Set light direction (from camera to origin, along negative Z-axis)
            light_pos = glm.vec3(-0.0, -1.0, 1.0)
            light_dir = glm.normalize(light_pos - self.position)  # Direction from asteroid to light
            shader.set_uniform_3f("u_LightDir", light_dir.x, light_dir.y, light_dir.z)
            # Draw each triangle with its normal
            for i in range(0, len(self.indices), 3):
                shader.set_uniform_1i("u_TriangleIndex", i // 3)
                normal = glm.normalize(normal_matrix * self.triangle_normals[i // 3])
                shader.set_uniform_3f("u_TriangleNormal", normal.x, normal.y, normal.z)
                gl_call(glDrawElements, draw_type, 3, GL_UNSIGNED_INT, ctypes.c_void_p(i * 4))