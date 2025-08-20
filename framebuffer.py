from OpenGL.GL import *
import numpy as np
from renderer import gl_call
import ctypes

class Texture:
    def __init__(self, width, height, internal_format=GL_RGBA, format=GL_RGBA, data_type=GL_FLOAT):
        self.renderer_id = gl_call(glGenTextures, 1)
        self.width = width
        self.height = height
        gl_call(glBindTexture, GL_TEXTURE_2D, self.renderer_id)
        gl_call(glTexImage2D, GL_TEXTURE_2D, 0, internal_format, width, height, 0, format, data_type, None)
        gl_call(glTexParameteri, GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
        gl_call(glTexParameteri, GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        gl_call(glTexParameteri, GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
        gl_call(glTexParameteri, GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
        gl_call(glBindTexture, GL_TEXTURE_2D, 0)

    def __del__(self):
        if hasattr(self, 'renderer_id') and self.renderer_id and glGetError is not None:
            try:
                gl_call(glDeleteTextures, 1, (ctypes.c_uint * 1)(self.renderer_id))
            except:
                pass
    
    def bind(self, slot=0):
        gl_call(glActiveTexture, GL_TEXTURE0 + slot)
        gl_call(glBindTexture, GL_TEXTURE_2D, self.renderer_id)
    
    def unbind(self):
        gl_call(glBindTexture, GL_TEXTURE_2D, 0)

class Framebuffer:
    def __init__(self, width, height):
        self.renderer_id = gl_call(glGenFramebuffers, 1)
        self.width = width
        self.height = height
        self.color_attachment = Texture(width, height)
        self.depth_attachment = Texture(width, height, GL_DEPTH_COMPONENT24, GL_DEPTH_COMPONENT)
        gl_call(glBindFramebuffer, GL_FRAMEBUFFER, self.renderer_id)
        gl_call(glFramebufferTexture2D, GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D, self.color_attachment.renderer_id, 0)
        gl_call(glFramebufferTexture2D, GL_FRAMEBUFFER, GL_DEPTH_ATTACHMENT, GL_TEXTURE_2D, self.depth_attachment.renderer_id, 0)
        
        status = gl_call(glCheckFramebufferStatus, GL_FRAMEBUFFER)
        if status != GL_FRAMEBUFFER_COMPLETE:
            raise RuntimeError(f"Framebuffer is not complete: {status}")
        
        gl_call(glBindFramebuffer, GL_FRAMEBUFFER, 0)
    
    def __del__(self):
        if hasattr(self, 'renderer_id') and self.renderer_id and glGetError is not None:
            try:
                gl_call(glDeleteFramebuffers, 1, (ctypes.c_uint * 1)(self.renderer_id))
            except:
                pass
        if hasattr(self, 'color_attachment') and self.color_attachment:
            self.color_attachment = None
        if hasattr(self, 'depth_attachment') and self.depth_attachment:
            self.depth_attachment = None
    
    def bind(self):
        gl_call(glBindFramebuffer, GL_FRAMEBUFFER, self.renderer_id)
        gl_call(glViewport, 0, 0, self.width, self.height)
    
    def unbind(self):
        gl_call(glBindFramebuffer, GL_FRAMEBUFFER, 0)
    
    def resize(self, width, height):
        self.width = width
        self.height = height
        self.color_attachment = Texture(width, height)
        self.depth_attachment = Texture(width, height, GL_DEPTH_COMPONENT, GL_DEPTH_COMPONENT)
        gl_call(glBindFramebuffer, GL_FRAMEBUFFER, self.renderer_id)
        gl_call(glFramebufferTexture2D, GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D, self.color_attachment.renderer_id, 0)
        gl_call(glFramebufferTexture2D, GL_FRAMEBUFFER, GL_DEPTH_ATTACHMENT, GL_TEXTURE_2D, self.depth_attachment.renderer_id, 0)
        gl_call(glBindFramebuffer, GL_FRAMEBUFFER, 0)