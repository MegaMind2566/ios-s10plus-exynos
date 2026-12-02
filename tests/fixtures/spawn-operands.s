// Original assembler control, never Apple code and never executed.
.text
.globl _b2l_spawn_operand_control
_b2l_spawn_operand_control:
    ldr x8, [x0]
    str w1, [x8, #180]
    stp w1, w2, [x8, #180]
    strh w1, [x8, #170]
    strb w2, [x8, #176]
    mov w1, #256
    mov x3, #0x120000
    str q1, [x8, #16]
    ret
