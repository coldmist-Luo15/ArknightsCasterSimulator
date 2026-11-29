; candidate: Torappu.Battle.SpineAnimator.get_useBakeMuzzle
; image=Assembly-CSharp.dll metadata_id=63802 token=0x600f93b
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
000000000257d2bc  f553bea9  stp      x21, x20, [sp, #-0x20]!
000000000257d2c0  f37b01a9  stp      x19, x30, [sp, #0x10]
000000000257d2c4  744805f0  adrp     x20, #0xce8c000
000000000257d2c8  550705b0  adrp     x21, #0xc666000
000000000257d2cc  883a7539  ldrb     w8, [x20, #0xd4e]
000000000257d2d0  b54645f9  ldr      x21, [x21, #0xa88]
000000000257d2d4  f30300aa  mov      x19, x0
000000000257d2d8  c8000037  tbnz     w8, #0, #0x257d2f0
000000000257d2dc  400705b0  adrp     x0, #0xc666000
000000000257d2e0  004445f9  ldr      x0, [x0, #0xa88]
000000000257d2e4  9f03f897  bl       #0x237e160
000000000257d2e8  28008052  mov      w8, #1
000000000257d2ec  883a3539  strb     w8, [x20, #0xd4e]
000000000257d2f0  a80240f9  ldr      x8, [x21]
000000000257d2f4  085d40f9  ldr      x8, [x8, #0xb8]
000000000257d2f8  001140f9  ldr      x0, [x8, #0x20]
000000000257d2fc  c00000b4  cbz      x0, #0x257d314
000000000257d300  e10313aa  mov      x1, x19
000000000257d304  f37b41a9  ldp      x19, x30, [sp, #0x10]
000000000257d308  e2031faa  mov      x2, xzr
000000000257d30c  f553c2a8  ldp      x21, x20, [sp], #0x20
000000000257d310  416aa314  b        #0x4e57c14 ; XLua.DelegateBridge.__Gen_Delegate_Imp21
000000000257d314  604a40f9  ldr      x0, [x19, #0x90]
000000000257d318  a00000b4  cbz      x0, #0x257d32c
000000000257d31c  f37b41a9  ldp      x19, x30, [sp, #0x10]
000000000257d320  e1031faa  mov      x1, xzr
000000000257d324  f553c2a8  ldp      x21, x20, [sp], #0x20
000000000257d328  9a190114  b        #0x25c3990 ; Torappu.Battle.BakeMuzzleController.get_isValid
000000000257d32c  d603f897  bl       #0x237e284
