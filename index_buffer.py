# index_buffer.py
from OpenGL.GL import *
from renderer import gl_call
import ctypes
import numpy as np

class IndexBuffer:
    def __init__(self, data, count):
        self.renderer_id = gl_call(glGenBuffers, 1)
        self.count = count
        # Ensure data is contiguous and uint32
        data = np.array(data, dtype=np.uint32)
        gl_call(glBindBuffer, GL_ELEMENT_ARRAY_BUFFER, self.renderer_id)
        gl_call(glBufferData, GL_ELEMENT_ARRAY_BUFFER, count * 4, data, GL_STATIC_DRAW)
    
    def __del__(self):
        if hasattr(self, 'renderer_id') and self.renderer_id and glGetError is not None:
            try:
                gl_call(glDeleteBuffers, 1, (ctypes.c_uint * 1)(self.renderer_id))
            except:
                pass
    
    def bind(self):
        gl_call(glBindBuffer, GL_ELEMENT_ARRAY_BUFFER, self.renderer_id)
    
    def unbind(self):
        gl_call(glBindBuffer, GL_ELEMENT_ARRAY_BUFFER, 0)
    
    def get_count(self):
        return self.count