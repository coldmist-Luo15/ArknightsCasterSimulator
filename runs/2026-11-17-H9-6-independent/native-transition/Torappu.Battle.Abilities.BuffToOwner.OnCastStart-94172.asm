; candidate: Torappu.Battle.Abilities.BuffToOwner.OnCastStart
; image=Assembly-CSharp.dll metadata_id=94172 token=0x6016fdd
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002f27fe0  f553bea9  stp      x21, x20, [sp, #-0x20]!
0000000002f27fe4  f37b01a9  stp      x19, x30, [sp, #0x10]
0000000002f27fe8  54fb04f0  adrp     x20, #0xce92000
0000000002f27fec  75c004f0  adrp     x21, #0xc736000
0000000002f27ff0  88f66c39  ldrb     w8, [x20, #0xb3d]
0000000002f27ff4  b52e42f9  ldr      x21, [x21, #0x458]
0000000002f27ff8  f30300aa  mov      x19, x0
0000000002f27ffc  c8000037  tbnz     w8, #0, #0x2f28014
0000000002f28000  60c004d0  adrp     x0, #0xc736000
0000000002f28004  002c42f9  ldr      x0, [x0, #0x458]
0000000002f28008  5658d197  bl       #0x237e160
0000000002f2800c  28008052  mov      w8, #1
0000000002f28010  88f62c39  strb     w8, [x20, #0xb3d]
0000000002f28014  a80240f9  ldr      x8, [x21]
0000000002f28018  085d40f9  ldr      x8, [x8, #0xb8]
0000000002f2801c  001540f9  ldr      x0, [x8, #0x28]
0000000002f28020  c00000b4  cbz      x0, #0x2f28038
0000000002f28024  e10313aa  mov      x1, x19
0000000002f28028  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002f2802c  e2031faa  mov      x2, xzr
0000000002f28030  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002f28034  8ec17c14  b        #0x4e5866c ; XLua.DelegateBridge.__Gen_Delegate_Imp27
0000000002f28038  7f060139  strb     wzr, [x19, #0x41]
0000000002f2803c  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002f28040  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002f28044  c0035fd6  ret      
