#version 330 core

layout(location = 0) in vec3 a_Position;

out float v_TriangleIndex;
out vec3 v_TriangleNormal;

uniform mat4 u_Model;
uniform mat4 u_ProjView;
uniform int u_TriangleIndex;
uniform vec3 u_TriangleNormal;

void main() {
    gl_Position = u_ProjView * u_Model * vec4(a_Position, 1.0);
    v_TriangleIndex = float(u_TriangleIndex);
    v_TriangleNormal = u_TriangleNormal; // Pass normal to fragment shader
}