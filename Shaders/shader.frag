#version 330 core

in float v_TriangleIndex;
in vec3 v_TriangleNormal;

out vec4 FragColor;

uniform int u_UseTexture;
uniform int u_TriangleIndex;
uniform vec3 u_LightDir;
uniform int u_IsAsteroid;  // New uniform to identify asteroids

void main() {
    // Color-code triangles by index for the ship, or use gray for asteroids
    vec3 triangleColors[6] = vec3[](
        vec3(0.2, 0.4, 0.8), // Red: 0, 3, 1
        vec3(0.2, 0.4, 0.8), // Green: 0, 2, 3
        vec3(1.0, 0.0, 0.0), // Blue: 1, 3, 4
        vec3(1.0, 0.0, 0.0), // Yellow: 3, 2, 4
        vec3(0.3, 0.3, 0.8), // Magenta: 0, 1, 4
        vec3(0.3, 0.3, 0.8)  // Cyan: 0, 4, 2
    );
    
    vec3 color;
    if (u_IsAsteroid == 1) {
        color = vec3(0.5, 0.5, 0.5); // Gray for asteroids
    } else {
        color = triangleColors[u_TriangleIndex];
    }
    
    // Compute diffuse lighting
    //float diffuse = 1.0;  // Constant brightness for testing
    float diffuse = max(dot(normalize(v_TriangleNormal), normalize(-u_LightDir)), 0.0);
    float brightness = 0.2 + 0.8 * diffuse; // Scale to [0.1, 1.0]
    
    // Apply brightness to color
    color = color * brightness;
    FragColor = vec4(color, 1.0);
}