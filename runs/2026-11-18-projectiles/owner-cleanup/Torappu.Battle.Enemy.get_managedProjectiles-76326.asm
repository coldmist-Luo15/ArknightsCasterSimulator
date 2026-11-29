; candidate: Torappu.Battle.Enemy.get_managedProjectiles
; image=Assembly-CSharp.dll metadata_id=76326 token=0x6012a27
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002a00ba0  f553bea9  stp      x21, x20, [sp, #-0x20]!
0000000002a00ba4  f37b01a9  stp      x19, x30, [sp, #0x10]
0000000002a00ba8  752405f0  adrp     x21, #0xce8f000
0000000002a00bac  f4e80490  adrp     x20, #0xc71c000
0000000002a00bb0  a8aa5939  ldrb     w8, [x21, #0x66a]
0000000002a00bb4  944646f9  ldr      x20, [x20, #0xc88]
0000000002a00bb8  f30300aa  mov      x19, x0
0000000002a00bbc  c8000037  tbnz     w8, #0, #0x2a00bd4
0000000002a00bc0  e0e80490  adrp     x0, #0xc71c000
0000000002a00bc4  004446f9  ldr      x0, [x0, #0xc88]
0000000002a00bc8  66f5e597  bl       #0x237e160
0000000002a00bcc  28008052  mov      w8, #1
0000000002a00bd0  a8aa1939  strb     w8, [x21, #0x66a]
0000000002a00bd4  800240f9  ldr      x0, [x20]
0000000002a00bd8  08e040b9  ldr      w8, [x0, #0xe0]
0000000002a00bdc  68000035  cbnz     w8, #0x2a00be8
0000000002a00be0  a0f5e597  bl       #0x237e260
0000000002a00be4  800240f9  ldr      x0, [x20]
0000000002a00be8  085c40f9  ldr      x8, [x0, #0xb8]
0000000002a00bec  00c940f9  ldr      x0, [x8, #0x190]
0000000002a00bf0  c00000b4  cbz      x0, #0x2a00c08
0000000002a00bf4  e10313aa  mov      x1, x19
0000000002a00bf8  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002a00bfc  e2031faa  mov      x2, xzr
0000000002a00c00  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002a00c04  70219914  b        #0x50491c4 ; XLua.DelegateBridge.__Gen_Delegate_Imp3663
0000000002a00c08  602642f9  ldr      x0, [x19, #0x448]
0000000002a00c0c  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002a00c10  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002a00c14  c0035fd6  ret      
