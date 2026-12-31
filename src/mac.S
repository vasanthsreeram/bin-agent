// Apple Silicon launcher. Embed the complete portable script, pass it to Bash.
.text
.globl _main
.p2align 2
_main:
    sub sp, sp, #48
    stp x29, x30, [sp, #32]
    adr x0, shell
    adr x2, flag
    stp x0, x2, [sp]
    adr x2, script
    stp x2, xzr, [sp, #16]
    mov x1, sp
    bl _execv
    mov w0, #127
    ldp x29, x30, [sp, #32]
    add sp, sp, #48
    ret
shell: .asciz "/bin/bash"
flag: .asciz "-c"
script: .incbin "bin/agent"
.byte 0
