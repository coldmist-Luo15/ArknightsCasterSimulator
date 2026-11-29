; candidate: Torappu.Battle.Abilities.RangedAttack.get_waitForProjectileInvalid
; image=Assembly-CSharp.dll metadata_id=90806 token=0x60162b7
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002e56898  f553bea9  stp      x21, x20, [sp, #-0x20]!
0000000002e5689c  f37b01a9  stp      x19, x30, [sp, #0x10]
0000000002e568a0  f4010590  adrp     x20, #0xce92000
0000000002e568a4  75c104f0  adrp     x21, #0xc685000
0000000002e568a8  88024939  ldrb     w8, [x20, #0x240]
0000000002e568ac  b58641f9  ldr      x21, [x21, #0x308]
0000000002e568b0  f30300aa  mov      x19, x0
0000000002e568b4  c8000037  tbnz     w8, #0, #0x2e568cc
0000000002e568b8  60c104f0  adrp     x0, #0xc685000
0000000002e568bc  008441f9  ldr      x0, [x0, #0x308]
0000000002e568c0  289ed497  bl       #0x237e160
0000000002e568c4  28008052  mov      w8, #1
0000000002e568c8  88020939  strb     w8, [x20, #0x240]
0000000002e568cc  a80240f9  ldr      x8, [x21]
0000000002e568d0  085d40f9  ldr      x8, [x8, #0xb8]
0000000002e568d4  000140f9  ldr      x0, [x8]
0000000002e568d8  c00000b4  cbz      x0, #0x2e568f0
0000000002e568dc  e10313aa  mov      x1, x19
0000000002e568e0  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002e568e4  e2031faa  mov      x2, xzr
0000000002e568e8  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002e568ec  ca048014  b        #0x4e57c14 ; XLua.DelegateBridge.__Gen_Delegate_Imp21
0000000002e568f0  60b24839  ldrb     w0, [x19, #0x22c]
0000000002e568f4  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002e568f8  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002e568fc  c0035fd6  ret      
