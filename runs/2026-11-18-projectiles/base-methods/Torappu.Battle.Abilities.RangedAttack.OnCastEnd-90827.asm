; candidate: Torappu.Battle.Abilities.RangedAttack.OnCastEnd
; image=Assembly-CSharp.dll metadata_id=90827 token=0x60162cc
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002e527d4  f60f1df8  str      x22, [sp, #-0x30]!
0000000002e527d8  f55301a9  stp      x21, x20, [sp, #0x10]
0000000002e527dc  f37b02a9  stp      x19, x30, [sp, #0x20]
0000000002e527e0  15020590  adrp     x21, #0xce92000
0000000002e527e4  96c104f0  adrp     x22, #0xc685000
0000000002e527e8  a8564939  ldrb     w8, [x21, #0x255]
0000000002e527ec  d68641f9  ldr      x22, [x22, #0x308]
0000000002e527f0  f403012a  mov      w20, w1
0000000002e527f4  f30300aa  mov      x19, x0
0000000002e527f8  c8000037  tbnz     w8, #0, #0x2e52810
0000000002e527fc  80c104f0  adrp     x0, #0xc685000
0000000002e52800  008441f9  ldr      x0, [x0, #0x308]
0000000002e52804  57aed497  bl       #0x237e160
0000000002e52808  28008052  mov      w8, #1
0000000002e5280c  a8560939  strb     w8, [x21, #0x255]
0000000002e52810  c80240f9  ldr      x8, [x22]
0000000002e52814  085d40f9  ldr      x8, [x8, #0xb8]
0000000002e52818  005540f9  ldr      x0, [x8, #0xa8]
0000000002e5281c  000100b4  cbz      x0, #0x2e5283c
0000000002e52820  e10313aa  mov      x1, x19
0000000002e52824  e203142a  mov      w2, w20
0000000002e52828  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002e5282c  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002e52830  e3031faa  mov      x3, xzr
0000000002e52834  f60743f8  ldr      x22, [sp], #0x30
0000000002e52838  439a8514  b        #0x4fb9144 ; XLua.DelegateBridge.__Gen_Delegate_Imp2640
0000000002e5283c  e00313aa  mov      x0, x19
0000000002e52840  e103142a  mov      w1, w20
0000000002e52844  e2031faa  mov      x2, xzr
0000000002e52848  65aeff97  bl       #0x2e3e1dc ; Torappu.Battle.Abilities.AbstractBasicAttack.OnCastEnd
0000000002e5284c  68b24839  ldrb     w8, [x19, #0x22c]
0000000002e52850  c8010034  cbz      w8, #0x2e52888
0000000002e52854  68b64839  ldrb     w8, [x19, #0x22d]
0000000002e52858  88010035  cbnz     w8, #0x2e52888
0000000002e5285c  28c104b0  adrp     x8, #0xc677000
0000000002e52860  086943f9  ldr      x8, [x8, #0x6d0]
0000000002e52864  08014039  ldrb     w8, [x8]
0000000002e52868  68000034  cbz      w8, #0x2e52874
0000000002e5286c  600240f9  ldr      x0, [x19]
0000000002e52870  dcdcd597  bl       #0x23c9be0
0000000002e52874  680240f9  ldr      x8, [x19]
0000000002e52878  e00313aa  mov      x0, x19
0000000002e5287c  09b942f9  ldr      x9, [x8, #0x570]
0000000002e52880  01bd42f9  ldr      x1, [x8, #0x578]
0000000002e52884  20013fd6  blr      x9
0000000002e52888  e00313aa  mov      x0, x19
0000000002e5288c  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002e52890  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002e52894  f60743f8  ldr      x22, [sp], #0x30
0000000002e52898  87110014  b        #0x2e56eb4 ; Torappu.Battle.Abilities.RangedAttack._ClearMountPointsCache
