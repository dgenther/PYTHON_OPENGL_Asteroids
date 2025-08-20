from OpenGL.GL import *
import os
import numpy as np
from renderer import gl_call

class Shader:
    def __init__(self, source_paths):
        self.renderer_id = self._create_shader(source_paths)
        self.uniform_cache = {}
    
    def __del__(self):
        if hasattr(self, 'renderer_id') and self.renderer_id and glGetError is not None:
            try:
                gl_call(glDeleteProgram, self.renderer_id)
            except:
                pass
    
    def _read_file_to_string(self, file_path):
        full_path = os.path.join(os.getcwd(), file_path.lstrip("/"))
        try:
            with open(full_path, "r") as f:
                return f.read()
        except Exception as e:
            print(f"Failed to read shader file {full_path}: {e}")
            return ""
    
    def _create_shader(self, source_paths):
        vertex_source = self._read_file_to_string(source_paths["vertex"])
        fragment_source = self._read_file_to_string(source_paths["fragment"])
        
        vertex_shader = gl_call(glCreateShader, GL_VERTEX_SHADER)
        gl_call(glShaderSource, vertex_shader, vertex_source)
        gl_call(glCompileShader, vertex_shader)
        if not gl_call(glGetShaderiv, vertex_shader, GL_COMPILE_STATUS):
            error = gl_call(glGetShaderInfoLog, vertex_shader)
            print(f"Vertex shader compilation failed: {error.decode()}")
        
        fragment_shader = gl_call(glCreateShader, GL_FRAGMENT_SHADER)
        gl_call(glShaderSource, fragment_shader, fragment_source)
        gl_call(glCompileShader, fragment_shader)
        if not gl_call(glGetShaderiv, fragment_shader, GL_COMPILE_STATUS):
            error = gl_call(glGetShaderInfoLog, fragment_shader)
            print(f"Fragment shader compilation failed: {error.decode()}")
        
        program = gl_call(glCreateProgram)
        gl_call(glAttachShader, program, vertex_shader)
        gl_call(glAttachShader, program, fragment_shader)
        gl_call(glLinkProgram, program)
        if not gl_call(glGetProgramiv, program, GL_LINK_STATUS):
            error = gl_call(glGetProgramInfoLog, program)
            print(f"Shader program linking failed: {error.decode()}")
        
        gl_call(glDeleteShader, vertex_shader)
        gl_call(glDeleteShader, fragment_shader)
        return program
    
    def bind(self):
        gl_call(glUseProgram, self.renderer_id)
    
    def unbind(self):
        gl_call(glUseProgram, 0)
    
    def set_uniform_1i(self, name, value):
        if name not in self.uniform_cache:
            self.uniform_cache[name] = gl_call(glGetUniformLocation, self.renderer_id, name.encode())
        gl_call(glUniform1i, self.uniform_cache[name], value)
    
    def set_uniform_1f(self, name, value):
        if name not in self.uniform_cache:
            self.uniform_cache[name] = gl_call(glGetUniformLocation, self.renderer_id, name.encode())
        gl_call(glUniform1f, self.uniform_cache[name], value)
    
    def set_uniform_4f(self, name, v0, v1, v2, v3):
        if name not in self.uniform_cache:
            self.uniform_cache[name] = gl_call(glGetUniformLocation, self.renderer_id, name.encode())
        gl_call(glUniform4f, self.uniform_cache[name], v0, v1, v2, v3)
    
    def set_uniform_3f(self, name, v0, v1, v2):
        if name not in self.uniform_cache:
            self.uniform_cache[name] = gl_call(glGetUniformLocation, self.renderer_id, name.encode())
        gl_call(glUniform3f, self.uniform_cache[name], v0, v1, v2)
    
    def set_uniform_mat4f(self, name, matrix):
        if name not in self.uniform_cache:
            self.uniform_cache[name] = gl_call(glGetUniformLocation, self.renderer_id, name.encode())
        matrix_array = np.array(matrix, dtype=np.float32).flatten('F')
        gl_call(glUniformMatrix4fv, self.uniform_cache[name], 1, GL_FALSE, matrix_array)