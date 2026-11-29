; candidate: Torappu.Battle.Entity.TryHookProjectile
; image=Assembly-CSharp.dll metadata_id=66626 token=0x6010443
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002676c34  f963bca9  stp      x25, x24, [sp, #-0x40]!
0000000002676c38  f75b01a9  stp      x23, x22, [sp, #0x10]
0000000002676c3c  f55302a9  stp      x21, x20, [sp, #0x20]
0000000002676c40  f37b03a9  stp      x19, x30, [sp, #0x30]
0000000002676c44  b94005f0  adrp     x25, #0xce8d000
0000000002676c48  b8fd04f0  adrp     x24, #0xc62d000
0000000002676c4c  28bb5c39  ldrb     w8, [x25, #0x72e]
0000000002676c50  182345f9  ldr      x24, [x24, #0xa40]
0000000002676c54  f30304aa  mov      x19, x4
0000000002676c58  f40303aa  mov      x20, x3
0000000002676c5c  f50302aa  mov      x21, x2
0000000002676c60  f60301aa  mov      x22, x1
0000000002676c64  f70300aa  mov      x23, x0
0000000002676c68  c8000037  tbnz     w8, #0, #0x2676c80
0000000002676c6c  a0fd04f0  adrp     x0, #0xc62d000
0000000002676c70  002045f9  ldr      x0, [x0, #0xa40]
0000000002676c74  3b1df497  bl       #0x237e160
0000000002676c78  28008052  mov      w8, #1
0000000002676c7c  28bb1c39  strb     w8, [x25, #0x72e]
0000000002676c80  000340f9  ldr      x0, [x24]
0000000002676c84  08e040b9  ldr      w8, [x0, #0xe0]
0000000002676c88  68000035  cbnz     w8, #0x2676c94
0000000002676c8c  751df497  bl       #0x237e260
0000000002676c90  000340f9  ldr      x0, [x24]
0000000002676c94  085c40f9  ldr      x8, [x0, #0xb8]
0000000002676c98  000944f9  ldr      x0, [x8, #0x810]
0000000002676c9c  800100b4  cbz      x0, #0x2676ccc
0000000002676ca0  e10317aa  mov      x1, x23
0000000002676ca4  e20316aa  mov      x2, x22
0000000002676ca8  e30315aa  mov      x3, x21
0000000002676cac  e40314aa  mov      x4, x20
0000000002676cb0  e50313aa  mov      x5, x19
0000000002676cb4  f37b43a9  ldp      x19, x30, [sp, #0x30]
0000000002676cb8  f55342a9  ldp      x21, x20, [sp, #0x20]
0000000002676cbc  f75b41a9  ldp      x23, x22, [sp, #0x10]
0000000002676cc0  e6031faa  mov      x6, xzr
0000000002676cc4  f963c4a8  ldp      x25, x24, [sp], #0x40
0000000002676cc8  cd29a514  b        #0x4fc13fc ; XLua.DelegateBridge.__Gen_Delegate_Imp2701
0000000002676ccc  e00315aa  mov      x0, x21
0000000002676cd0  e1031faa  mov      x1, xzr
0000000002676cd4  bf0200f9  str      xzr, [x21]
0000000002676cd8  0f1df497  bl       #0x237e114
0000000002676cdc  e00314aa  mov      x0, x20
0000000002676ce0  e1031faa  mov      x1, xzr
0000000002676ce4  9f0200f9  str      xzr, [x20]
0000000002676ce8  0b1df497  bl       #0x237e114
0000000002676cec  48008052  mov      w8, #2
0000000002676cf0  680200b9  str      w8, [x19]
0000000002676cf4  f37b43a9  ldp      x19, x30, [sp, #0x30]
0000000002676cf8  f55342a9  ldp      x21, x20, [sp, #0x20]
0000000002676cfc  f75b41a9  ldp      x23, x22, [sp, #0x10]
0000000002676d00  e0031f2a  mov      w0, wzr
0000000002676d04  f963c4a8  ldp      x25, x24, [sp], #0x40
0000000002676d08  c0035fd6  ret      
