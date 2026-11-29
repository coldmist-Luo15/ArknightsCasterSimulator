; candidate: Torappu.Battle.Character.Born
; image=Assembly-CSharp.dll metadata_id=75940 token=0x60128a5
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
00000000029b8150  f553bea9  stp      x21, x20, [sp, #-0x20]!
00000000029b8154  f37b01a9  stp      x19, x30, [sp, #0x10]
00000000029b8158  b52605f0  adrp     x21, #0xce8f000
00000000029b815c  74ec0490  adrp     x20, #0xc744000
00000000029b8160  a8e65039  ldrb     w8, [x21, #0x439]
00000000029b8164  94de46f9  ldr      x20, [x20, #0xdb8]
00000000029b8168  f30300aa  mov      x19, x0
00000000029b816c  88010037  tbnz     w8, #0, #0x29b819c
00000000029b8170  60ec0490  adrp     x0, #0xc744000
00000000029b8174  00dc46f9  ldr      x0, [x0, #0xdb8]
00000000029b8178  fa17e797  bl       #0x237e160
00000000029b817c  e0e304b0  adrp     x0, #0xc635000
00000000029b8180  006445f9  ldr      x0, [x0, #0xac8]
00000000029b8184  f717e797  bl       #0x237e160
00000000029b8188  20e704d0  adrp     x0, #0xc69e000
00000000029b818c  00b042f9  ldr      x0, [x0, #0x560]
00000000029b8190  f417e797  bl       #0x237e160
00000000029b8194  28008052  mov      w8, #1
00000000029b8198  a8e61039  strb     w8, [x21, #0x439]
00000000029b819c  800240f9  ldr      x0, [x20]
00000000029b81a0  08e040b9  ldr      w8, [x0, #0xe0]
00000000029b81a4  68000035  cbnz     w8, #0x29b81b0
00000000029b81a8  2e18e797  bl       #0x237e260
00000000029b81ac  800240f9  ldr      x0, [x20]
00000000029b81b0  085c40f9  ldr      x8, [x0, #0xb8]
00000000029b81b4  00dd41f9  ldr      x0, [x8, #0x3b8]
00000000029b81b8  c00000b4  cbz      x0, #0x29b81d0
00000000029b81bc  e10313aa  mov      x1, x19
00000000029b81c0  f37b41a9  ldp      x19, x30, [sp, #0x10]
00000000029b81c4  e2031faa  mov      x2, xzr
00000000029b81c8  f553c2a8  ldp      x21, x20, [sp], #0x20
00000000029b81cc  28819214  b        #0x4e5866c ; XLua.DelegateBridge.__Gen_Delegate_Imp27
00000000029b81d0  e00313aa  mov      x0, x19
00000000029b81d4  e1031faa  mov      x1, xzr
00000000029b81d8  e0c9f297  bl       #0x266a958 ; Torappu.Battle.Entity.get_originTile
00000000029b81dc  a00600b4  cbz      x0, #0x29b82b0
00000000029b81e0  f5e304b0  adrp     x21, #0xc635000
00000000029b81e4  b56645f9  ldr      x21, [x21, #0xac8]
00000000029b81e8  e1031faa  mov      x1, xzr
00000000029b81ec  b07d0294  bl       #0x2a578ac ; Torappu.Battle.VisualObject.get_gridPosition
00000000029b81f0  a80240f9  ldr      x8, [x21]
00000000029b81f4  f40300aa  mov      x20, x0
00000000029b81f8  09e140b9  ldr      w9, [x8, #0xe0]
00000000029b81fc  89000035  cbnz     w9, #0x29b820c
00000000029b8200  e00308aa  mov      x0, x8
00000000029b8204  1718e797  bl       #0x237e260
00000000029b8208  a80240f9  ldr      x8, [x21]
00000000029b820c  085d40f9  ldr      x8, [x8, #0xb8]
00000000029b8210  e00314aa  mov      x0, x20
00000000029b8214  e2031faa  mov      x2, xzr
00000000029b8218  013140f9  ldr      x1, [x8, #0x60]
00000000029b821c  ed445994  bl       #0x40095d0 ; Torappu.GridPosition.op_Inequality
00000000029b8220  00010036  tbz      w0, #0, #0x29b8240
00000000029b8224  e00313aa  mov      x0, x19
00000000029b8228  e1031faa  mov      x1, xzr
00000000029b822c  cbc9f297  bl       #0x266a958 ; Torappu.Battle.Entity.get_originTile
00000000029b8230  000400b4  cbz      x0, #0x29b82b0
00000000029b8234  e1031faa  mov      x1, xzr
00000000029b8238  9bd2f997  bl       #0x282cca4 ; Torappu.Battle.Tile.get_isHidden
00000000029b823c  40030037  tbnz     w0, #0, #0x29b82a4
00000000029b8240  34e704d0  adrp     x20, #0xc69e000
00000000029b8244  94b242f9  ldr      x20, [x20, #0x560]
00000000029b8248  e00313aa  mov      x0, x19
00000000029b824c  e1031faa  mov      x1, xzr
00000000029b8250  6381f097  bl       #0x25d87dc ; Torappu.Battle.BObject.Born
00000000029b8254  800240f9  ldr      x0, [x20]
00000000029b8258  74a641f9  ldr      x20, [x19, #0x348]
00000000029b825c  08e040b9  ldr      w8, [x0, #0xe0]
00000000029b8260  48000035  cbnz     w8, #0x29b8268
00000000029b8264  ff17e797  bl       #0x237e260
00000000029b8268  e00314aa  mov      x0, x20
00000000029b826c  e1031faa  mov      x1, xzr
00000000029b8270  e2031faa  mov      x2, xzr
00000000029b8274  99a0b795  bl       #0x97a04d8
00000000029b8278  60010036  tbz      w0, #0, #0x29b82a4
00000000029b827c  60a641f9  ldr      x0, [x19, #0x348]
00000000029b8280  800100b4  cbz      x0, #0x29b82b0
00000000029b8284  e1031faa  mov      x1, xzr
00000000029b8288  1d9bb795  bl       #0x979eefc
00000000029b828c  200100b4  cbz      x0, #0x29b82b0
00000000029b8290  f37b41a9  ldp      x19, x30, [sp, #0x10]
00000000029b8294  21008052  mov      w1, #1
00000000029b8298  e2031faa  mov      x2, xzr
00000000029b829c  f553c2a8  ldp      x21, x20, [sp], #0x20
00000000029b82a0  e6a1b715  b        #0x97a0a38
00000000029b82a4  f37b41a9  ldp      x19, x30, [sp, #0x10]
00000000029b82a8  f553c2a8  ldp      x21, x20, [sp], #0x20
00000000029b82ac  c0035fd6  ret      
00000000029b82b0  f517e797  bl       #0x237e284
