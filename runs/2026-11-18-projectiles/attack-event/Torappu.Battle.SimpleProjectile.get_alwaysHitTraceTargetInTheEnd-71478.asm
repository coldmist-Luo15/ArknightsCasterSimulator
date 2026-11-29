; candidate: Torappu.Battle.SimpleProjectile.get_alwaysHitTraceTargetInTheEnd
; image=Assembly-CSharp.dll metadata_id=71478 token=0x6011737
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
000000000285ca14  f553bea9  stp      x21, x20, [sp, #-0x20]!
000000000285ca18  f37b01a9  stp      x19, x30, [sp, #0x10]
000000000285ca1c  943105d0  adrp     x20, #0xce8e000
000000000285ca20  95eb04f0  adrp     x21, #0xc5cf000
000000000285ca24  88525b39  ldrb     w8, [x20, #0x6d4]
000000000285ca28  b57a46f9  ldr      x21, [x21, #0xcf0]
000000000285ca2c  f30300aa  mov      x19, x0
000000000285ca30  c8000037  tbnz     w8, #0, #0x285ca48
000000000285ca34  80eb04f0  adrp     x0, #0xc5cf000
000000000285ca38  007846f9  ldr      x0, [x0, #0xcf0]
000000000285ca3c  c985ec97  bl       #0x237e160
000000000285ca40  28008052  mov      w8, #1
000000000285ca44  88521b39  strb     w8, [x20, #0x6d4]
000000000285ca48  a80240f9  ldr      x8, [x21]
000000000285ca4c  085d40f9  ldr      x8, [x8, #0xb8]
000000000285ca50  001540f9  ldr      x0, [x8, #0x28]
000000000285ca54  c00000b4  cbz      x0, #0x285ca6c
000000000285ca58  e10313aa  mov      x1, x19
000000000285ca5c  f37b41a9  ldp      x19, x30, [sp, #0x10]
000000000285ca60  e2031faa  mov      x2, xzr
000000000285ca64  f553c2a8  ldp      x21, x20, [sp], #0x20
000000000285ca68  6bec9714  b        #0x4e57c14 ; XLua.DelegateBridge.__Gen_Delegate_Imp21
000000000285ca6c  60ae4639  ldrb     w0, [x19, #0x1ab]
000000000285ca70  f37b41a9  ldp      x19, x30, [sp, #0x10]
000000000285ca74  f553c2a8  ldp      x21, x20, [sp], #0x20
000000000285ca78  c0035fd6  ret      
