from OpenGL.GL import *
from renderer import gl_call
import ctypes

class VertexBuffer:
    def __init__(self, data, size):
        self.renderer_id = gl_call(glGenBuffers, 1)
        gl_call(glBindBuffer, GL_ARRAY_BUFFER, self.renderer_id)
        gl_call(glBufferData, GL_ARRAY_BUFFER, size, data, GL_STATIC_DRAW)
    
    def __del__(self):
        if hasattr(self, 'renderer_id') and self.renderer_id and glGetError is not None:
            try:
                gl_call(glDeleteBuffers, 1, (ctypes.c_uint * 1)(self.renderer_id))
            except:
                pass
    
    def bind(self):
        gl_call(glBindBuffer, GL_ARRAY_BUFFER, self.renderer_id)
    
    def unbind(self):
        gl_call(glBindBuffer, GL_ARRAY_BUFFER, 0)