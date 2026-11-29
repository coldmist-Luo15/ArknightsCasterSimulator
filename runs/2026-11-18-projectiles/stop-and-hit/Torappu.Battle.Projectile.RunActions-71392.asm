; candidate: Torappu.Battle.Projectile.RunActions
; image=Assembly-CSharp.dll metadata_id=71392 token=0x60116e1
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
000000000285a4c0  f75bbda9  stp      x23, x22, [sp, #-0x30]!
000000000285a4c4  f55301a9  stp      x21, x20, [sp, #0x10]
000000000285a4c8  f37b02a9  stp      x19, x30, [sp, #0x20]
000000000285a4cc  b6310590  adrp     x22, #0xce8e000
000000000285a4d0  77f204b0  adrp     x23, #0xc6a7000
000000000285a4d4  c8325a39  ldrb     w8, [x22, #0x68c]
000000000285a4d8  f71a40f9  ldr      x23, [x23, #0x30]
000000000285a4dc  f30302aa  mov      x19, x2
000000000285a4e0  f403012a  mov      w20, w1
000000000285a4e4  f50300aa  mov      x21, x0
000000000285a4e8  c8000037  tbnz     w8, #0, #0x285a500
000000000285a4ec  60f204b0  adrp     x0, #0xc6a7000
000000000285a4f0  001840f9  ldr      x0, [x0, #0x30]
000000000285a4f4  1b8fec97  bl       #0x237e160
000000000285a4f8  28008052  mov      w8, #1
000000000285a4fc  c8321a39  strb     w8, [x22, #0x68c]
000000000285a500  e80240f9  ldr      x8, [x23]
000000000285a504  085d40f9  ldr      x8, [x8, #0xb8]
000000000285a508  007941f9  ldr      x0, [x8, #0x2f0]
000000000285a50c  200100b4  cbz      x0, #0x285a530
000000000285a510  e10315aa  mov      x1, x21
000000000285a514  e203142a  mov      w2, w20
000000000285a518  e30313aa  mov      x3, x19
000000000285a51c  f37b42a9  ldp      x19, x30, [sp, #0x20]
000000000285a520  f55341a9  ldp      x21, x20, [sp, #0x10]
000000000285a524  e4031faa  mov      x4, xzr
000000000285a528  f75bc3a8  ldp      x23, x22, [sp], #0x30
000000000285a52c  c7409f14  b        #0x502a848 ; XLua.DelegateBridge.__Gen_Delegate_Imp3453
000000000285a530  a03240f9  ldr      x0, [x21, #0x60]
000000000285a534  e00000b4  cbz      x0, #0x285a550
000000000285a538  e103142a  mov      w1, w20
000000000285a53c  e20313aa  mov      x2, x19
000000000285a540  f37b42a9  ldp      x19, x30, [sp, #0x20]
000000000285a544  f55341a9  ldp      x21, x20, [sp, #0x10]
000000000285a548  f75bc3a8  ldp      x23, x22, [sp], #0x30
000000000285a54c  02000014  b        #0x285a554 ; .ActionController.RunActionsOnTile
000000000285a550  4d8fec97  bl       #0x237e284
