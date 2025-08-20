#version 330 core

layout(location = 0) in vec3 a_Position;
layout(location = 1) in vec3 a_InstancePos;
layout(location = 2) in vec3 a_Color;
layout(location = 3) in float a_Size;

out vec3 v_Color;
out vec2 v_UV;

uniform mat4 u_ProjView;

void main() {
    // Map a_Position to UV coordinates
    v_UV = (a_Position.xy + vec2(0.5, 0.5)); // Map [-0.5, 0.5] to [0, 1]
    vec3 world_pos = a_InstancePos + a_Position * a_Size;
    gl_Position = u_ProjView * vec4(world_pos, 1.0);
    v_Color = a_Color;
}