// Original complete guarded-leaf control, assembled but never executed.
.text
.globl _b2l_spawn_leaf_control
_b2l_spawn_leaf_control:
    cbz x0, 1f
    ldr x8, [x0]
    cbz x8, 1f
    mov w0, #0
    stp w1, w2, [x8, #180]
    ret
1:
    mov w0, #22
    ret
