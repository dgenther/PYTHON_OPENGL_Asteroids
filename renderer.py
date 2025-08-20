from OpenGL.GL import *

def gl_call(func, *args, **kwargs):
    """Wrapper for OpenGL calls to check for errors."""
    result = func(*args, **kwargs)
    error = glGetError()
    if error != GL_NO_ERROR:
        print(f"OpenGL Error: {error} in {func.__name__}")
    return result