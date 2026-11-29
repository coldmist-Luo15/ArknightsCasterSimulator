; candidate: Torappu.Battle.Abilities.RangedAttack.UpdateTargets
; image=Assembly-CSharp.dll metadata_id=90816 token=0x60162c1
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002e52498  f60f1df8  str      x22, [sp, #-0x30]!
0000000002e5249c  f55301a9  stp      x21, x20, [sp, #0x10]
0000000002e524a0  f37b02a9  stp      x19, x30, [sp, #0x20]
0000000002e524a4  15020590  adrp     x21, #0xce92000
0000000002e524a8  96c104f0  adrp     x22, #0xc685000
0000000002e524ac  a82a4939  ldrb     w8, [x21, #0x24a]
0000000002e524b0  d68641f9  ldr      x22, [x22, #0x308]
0000000002e524b4  f403012a  mov      w20, w1
0000000002e524b8  f30300aa  mov      x19, x0
0000000002e524bc  c8000037  tbnz     w8, #0, #0x2e524d4
0000000002e524c0  80c104f0  adrp     x0, #0xc685000
0000000002e524c4  008441f9  ldr      x0, [x0, #0x308]
0000000002e524c8  26afd497  bl       #0x237e160
0000000002e524cc  28008052  mov      w8, #1
0000000002e524d0  a82a0939  strb     w8, [x21, #0x24a]
0000000002e524d4  c80240f9  ldr      x8, [x22]
0000000002e524d8  085d40f9  ldr      x8, [x8, #0xb8]
0000000002e524dc  002940f9  ldr      x0, [x8, #0x50]
0000000002e524e0  000100b4  cbz      x0, #0x2e52500
0000000002e524e4  82020012  and      w2, w20, #1
0000000002e524e8  e10313aa  mov      x1, x19
0000000002e524ec  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002e524f0  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002e524f4  e3031faa  mov      x3, xzr
0000000002e524f8  f60743f8  ldr      x22, [sp], #0x30
0000000002e524fc  7e358014  b        #0x4e5faf4 ; XLua.DelegateBridge.__Gen_Delegate_Imp87
0000000002e52500  81020012  and      w1, w20, #1
0000000002e52504  e00313aa  mov      x0, x19
0000000002e52508  e2031faa  mov      x2, xzr
0000000002e5250c  9e1edc97  bl       #0x2559f84 ; Torappu.Battle.AbilityStandard.UpdateTargets
0000000002e52510  f403002a  mov      w20, w0
0000000002e52514  e00313aa  mov      x0, x19
0000000002e52518  ca110094  bl       #0x2e56c40 ; Torappu.Battle.Abilities.RangedAttack.RebuildMountPointCacheIfNeeded
0000000002e5251c  80020012  and      w0, w20, #1
0000000002e52520  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002e52524  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002e52528  f60743f8  ldr      x22, [sp], #0x30
0000000002e5252c  c0035fd6  ret      
