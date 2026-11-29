; candidate: .TokenCard.get_cost
; image=Assembly-CSharp.dll metadata_id=66080 token=0x6010221
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002658934  f553bea9  stp      x21, x20, [sp, #-0x20]!
0000000002658938  f37b01a9  stp      x19, x30, [sp, #0x10]
000000000265893c  b44105b0  adrp     x20, #0xce8d000
0000000002658940  f5fb04b0  adrp     x21, #0xc5d5000
0000000002658944  885e5539  ldrb     w8, [x20, #0x557]
0000000002658948  b54e43f9  ldr      x21, [x21, #0x698]
000000000265894c  f30300aa  mov      x19, x0
0000000002658950  c8000037  tbnz     w8, #0, #0x2658968
0000000002658954  e0fb04b0  adrp     x0, #0xc5d5000
0000000002658958  004c43f9  ldr      x0, [x0, #0x698]
000000000265895c  0196f497  bl       #0x237e160
0000000002658960  28008052  mov      w8, #1
0000000002658964  885e1539  strb     w8, [x20, #0x557]
0000000002658968  a80240f9  ldr      x8, [x21]
000000000265896c  085d40f9  ldr      x8, [x8, #0xb8]
0000000002658970  002540f9  ldr      x0, [x8, #0x48]
0000000002658974  c00000b4  cbz      x0, #0x265898c
0000000002658978  e10313aa  mov      x1, x19
000000000265897c  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002658980  e2031faa  mov      x2, xzr
0000000002658984  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002658988  920ca014  b        #0x4e5bbd0 ; XLua.DelegateBridge.__Gen_Delegate_Imp54
000000000265898c  68824739  ldrb     w8, [x19, #0x1e0]
0000000002658990  a8000034  cbz      w8, #0x26589a4
0000000002658994  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002658998  e0031f2a  mov      w0, wzr
000000000265899c  f553c2a8  ldp      x21, x20, [sp], #0x20
00000000026589a0  c0035fd6  ret      
00000000026589a4  e00313aa  mov      x0, x19
00000000026589a8  f37b41a9  ldp      x19, x30, [sp, #0x10]
00000000026589ac  e1031faa  mov      x1, xzr
00000000026589b0  f553c2a8  ldp      x21, x20, [sp], #0x20
00000000026589b4  a1c6ff17  b        #0x264a438 ; .Card.get_cost
