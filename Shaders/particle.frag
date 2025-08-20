#version 330 core

in vec3 v_Color;
in vec2 v_UV;
out vec4 FragColor;

void main() {
    float dist = length(v_UV - vec2(0.5, 0.5));
    float alpha = smoothstep(0.5, 0.4, dist); // Tighter falloff for more solid appearance
    FragColor = vec4(v_Color, alpha);
}