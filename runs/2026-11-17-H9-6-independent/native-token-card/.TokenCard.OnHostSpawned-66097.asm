; candidate: .TokenCard.OnHostSpawned
; image=Assembly-CSharp.dll metadata_id=66097 token=0x6010232
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002659b24  f553bea9  stp      x21, x20, [sp, #-0x20]!
0000000002659b28  f37b01a9  stp      x19, x30, [sp, #0x10]
0000000002659b2c  b4410590  adrp     x20, #0xce8d000
0000000002659b30  f5fb0490  adrp     x21, #0xc5d5000
0000000002659b34  88a25539  ldrb     w8, [x20, #0x568]
0000000002659b38  b54e43f9  ldr      x21, [x21, #0x698]
0000000002659b3c  f30300aa  mov      x19, x0
0000000002659b40  c8000037  tbnz     w8, #0, #0x2659b58
0000000002659b44  e0fb0490  adrp     x0, #0xc5d5000
0000000002659b48  004c43f9  ldr      x0, [x0, #0x698]
0000000002659b4c  8591f497  bl       #0x237e160
0000000002659b50  28008052  mov      w8, #1
0000000002659b54  88a21539  strb     w8, [x20, #0x568]
0000000002659b58  a80240f9  ldr      x8, [x21]
0000000002659b5c  085d40f9  ldr      x8, [x8, #0xb8]
0000000002659b60  006940f9  ldr      x0, [x8, #0xd0]
0000000002659b64  c00000b4  cbz      x0, #0x2659b7c
0000000002659b68  e10313aa  mov      x1, x19
0000000002659b6c  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002659b70  e2031faa  mov      x2, xzr
0000000002659b74  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002659b78  bdfa9f14  b        #0x4e5866c ; XLua.DelegateBridge.__Gen_Delegate_Imp27
0000000002659b7c  28008052  mov      w8, #1
0000000002659b80  68320739  strb     w8, [x19, #0x1cc]
0000000002659b84  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002659b88  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002659b8c  c0035fd6  ret      
