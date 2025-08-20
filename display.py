import glfw
from OpenGL.GL import *

class Display:
    class Mode:
        WINDOWED = "windowed"
        FULLSCREEN = "fullscreen"
        WINDOWED_FULLSCREEN = "windowed_fullscreen"

    def __init__(self, width, height, title, mode=Mode.WINDOWED):
        self.width = width
        self.height = height
        self.title = title
        self.mode = mode
        self.windowed_width = width
        self.windowed_height = height
        self.vsync = True
        self.window = None
        
        if not glfw.init():
            raise RuntimeError("Failed to initialize GLFW")
        
        self._create_window()
    
    def cleanup(self):
        if self.window:
            try:
                glfw.destroy_window(self.window)
            except:
                pass
            self.window = None
    
    def __del__(self):
        # No need to call glfw.destroy_window here, as cleanup() handles it
        pass
    
    def _create_window(self):
        glfw.window_hint(glfw.CONTEXT_VERSION_MAJOR, 3)
        glfw.window_hint(glfw.CONTEXT_VERSION_MINOR, 3)
        glfw.window_hint(glfw.OPENGL_PROFILE, glfw.OPENGL_CORE_PROFILE)
        
        if self.mode == self.Mode.FULLSCREEN:
            monitor = glfw.get_primary_monitor()
            vidmode = glfw.get_video_mode(monitor)
            self.width = vidmode.size.width
            self.height = vidmode.size.height
            self.window = glfw.create_window(self.width, self.height, self.title, monitor, None)
        elif self.mode == self.Mode.WINDOWED_FULLSCREEN:
            monitor = glfw.get_primary_monitor()
            vidmode = glfw.get_video_mode(monitor)
            self.width = vidmode.size.width
            self.height = vidmode.size.height
            glfw.window_hint(glfw.RED_BITS, vidmode.red_bits)
            glfw.window_hint(glfw.GREEN_BITS, vidmode.green_bits)
            glfw.window_hint(glfw.BLUE_BITS, vidmode.blue_bits)
            glfw.window_hint(glfw.REFRESH_RATE, vidmode.refresh_rate)
            self.window = glfw.create_window(self.width, self.height, self.title, None, None)
            glfw.set_window_monitor(self.window, None, 0, 0, self.width, self.height, vidmode.refresh_rate)
        else:
            self.window = glfw.create_window(self.width, self.height, self.title, None, None)
        
        if not self.window:
            glfw.terminate()
            raise RuntimeError("Failed to create GLFW window")
        
        glfw.make_context_current(self.window)
        self.set_vsync(self.vsync)
        self.update_viewport(self.width, self.height)
    
    def update_viewport(self, width, height):
        if self.width != width or self.height != height:
            self.width = width
            self.height = height
            glViewport(0, 0, width, height)
    
    def set_resolution(self, width, height):
        self.windowed_width = width
        self.windowed_height = height
        if self.mode == self.Mode.WINDOWED:
            self.width = width
            self.height = height
            glfw.set_window_size(self.window, width, height)
        self._update_window()
    
    def set_mode(self, mode):
        self.mode = mode
        self._update_window()
    
    def toggle_fullscreen(self):
        self.mode = self.Mode.WINDOWED if self.mode == self.Mode.FULLSCREEN else self.Mode.FULLSCREEN
        self._update_window()
    
    def _update_window(self):
        if not self.window:
            return
        
        if self.mode == self.Mode.FULLSCREEN:
            monitor = glfw.get_primary_monitor()
            vidmode = glfw.get_video_mode(monitor)
            self.width = vidmode.size.width
            self.height = vidmode.size.height
            glfw.set_window_monitor(self.window, monitor, 0, 0, self.width, self.height, vidmode.refresh_rate)
        elif self.mode == self.Mode.WINDOWED_FULLSCREEN:
            monitor = glfw.get_primary_monitor()
            vidmode = glfw.get_video_mode(monitor)
            self.width = vidmode.size.width
            self.height = vidmode.size.height
            glfw.set_window_monitor(self.window, None, 0, 0, self.width, self.height, vidmode.refresh_rate)
        else:
            glfw.set_window_monitor(self.window, None, 100, 100, self.windowed_width, self.windowed_height, 0)
            self.width = self.windowed_width
            self.height = self.windowed_height
        self.update_viewport(self.width, self.height)
    
    def get_resolution(self):
        return self.width, self.height
    
    def should_close(self):
        return glfw.window_should_close(self.window) if self.window else True
    
    def swap_buffers(self):
        if self.window:
            glfw.swap_buffers(self.window)
    
    def poll_events(self):
        glfw.poll_events()
    
    def set_vsync(self, enabled):
        self.vsync = enabled
        if self.window:
            glfw.swap_interval(1 if self.vsync else 0)
    
    def get_window(self):
        return self.window
    
    def framebuffer_size_callback(self, window, width, height):
        self.update_viewport(width, height)