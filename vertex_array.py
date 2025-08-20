from OpenGL.GL import *
from renderer import gl_call
from vertex_buffer import VertexBuffer
import ctypes

class VertexBufferLayout:
    def __init__(self):
        self.elements = []
        self.stride = 0
    
    def push_float(self, count):
        self.elements.append((GL_FLOAT, count, GL_FALSE))
        self.stride += count * 4  # 4 bytes per float
    
    def get_elements(self):
        return self.elements
    
    def get_stride(self):
        return self.stride

class VertexArray:
    def __init__(self):
        self.renderer_id = gl_call(glGenVertexArrays, 1)
        gl_call(glBindVertexArray, self.renderer_id)
    
    def __del__(self):
        if hasattr(self, 'renderer_id') and self.renderer_id and glGetError is not None:
            try:
                gl_call(glDeleteVertexArrays, 1, (ctypes.c_uint * 1)(self.renderer_id))
            except:
                pass
    
    def add_buffer(self, vb: VertexBuffer, layout: VertexBufferLayout, divisor=0):
        self.bind()
        vb.bind()
        offset = 0
        for index, (gl_type, count, normalized) in enumerate(layout.get_elements()):
            gl_call(glEnableVertexAttribArray, index)
            gl_call(glVertexAttribPointer, index, count, gl_type, normalized, layout.get_stride(), ctypes.c_void_p(offset))
            if divisor > 0:
                gl_call(glVertexAttribDivisor, index, divisor)  # Set divisor for instanced rendering
            offset += count * 4  # 4 bytes per float
        # Disable unused attributes for safety
        for index in range(len(layout.get_elements()), 3):
            gl_call(glDisableVertexAttribArray, index)
    
    def bind(self):
        gl_call(glBindVertexArray, self.renderer_id)
    
    def unbind(self):
        gl_call(glBindVertexArray, 0)