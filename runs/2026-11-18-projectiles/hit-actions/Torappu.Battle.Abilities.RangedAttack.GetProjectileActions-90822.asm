; candidate: Torappu.Battle.Abilities.RangedAttack.GetProjectileActions
; image=Assembly-CSharp.dll metadata_id=90822 token=0x60162c7
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002e5198c  f75bbda9  stp      x23, x22, [sp, #-0x30]!
0000000002e51990  f55301a9  stp      x21, x20, [sp, #0x10]
0000000002e51994  f37b02a9  stp      x19, x30, [sp, #0x20]
0000000002e51998  160205b0  adrp     x22, #0xce92000
0000000002e5199c  b7c10490  adrp     x23, #0xc685000
0000000002e519a0  c8424939  ldrb     w8, [x22, #0x250]
0000000002e519a4  f78641f9  ldr      x23, [x23, #0x308]
0000000002e519a8  f40302aa  mov      x20, x2
0000000002e519ac  f503012a  mov      w21, w1
0000000002e519b0  f30300aa  mov      x19, x0
0000000002e519b4  c8000037  tbnz     w8, #0, #0x2e519cc
0000000002e519b8  a0c10490  adrp     x0, #0xc685000
0000000002e519bc  008441f9  ldr      x0, [x0, #0x308]
0000000002e519c0  e8b1d497  bl       #0x237e160
0000000002e519c4  28008052  mov      w8, #1
0000000002e519c8  c8420939  strb     w8, [x22, #0x250]
0000000002e519cc  e80240f9  ldr      x8, [x23]
0000000002e519d0  085d40f9  ldr      x8, [x8, #0xb8]
0000000002e519d4  004140f9  ldr      x0, [x8, #0x80]
0000000002e519d8  200100b4  cbz      x0, #0x2e519fc
0000000002e519dc  e10313aa  mov      x1, x19
0000000002e519e0  e203152a  mov      w2, w21
0000000002e519e4  e30314aa  mov      x3, x20
0000000002e519e8  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002e519ec  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002e519f0  e4031faa  mov      x4, xzr
0000000002e519f4  f75bc3a8  ldp      x23, x22, [sp], #0x30
0000000002e519f8  a7958514  b        #0x4fb7094 ; XLua.DelegateBridge.__Gen_Delegate_Imp2624
0000000002e519fc  75000034  cbz      w21, #0x2e51a08
0000000002e51a00  e0031faa  mov      x0, xzr
0000000002e51a04  0f000014  b        #0x2e51a40
0000000002e51a08  28c104d0  adrp     x8, #0xc677000
0000000002e51a0c  086943f9  ldr      x8, [x8, #0x6d0]
0000000002e51a10  740241f9  ldr      x20, [x19, #0x200]
0000000002e51a14  08014039  ldrb     w8, [x8]
0000000002e51a18  68000034  cbz      w8, #0x2e51a24
0000000002e51a1c  600240f9  ldr      x0, [x19]
0000000002e51a20  70e0d597  bl       #0x23c9be0
0000000002e51a24  680240f9  ldr      x8, [x19]
0000000002e51a28  e00313aa  mov      x0, x19
0000000002e51a2c  e10314aa  mov      x1, x20
0000000002e51a30  09b142f9  ldr      x9, [x8, #0x560]
0000000002e51a34  02b542f9  ldr      x2, [x8, #0x568]
0000000002e51a38  20013fd6  blr      x9
0000000002e51a3c  600241f9  ldr      x0, [x19, #0x200]
0000000002e51a40  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002e51a44  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002e51a48  f75bc3a8  ldp      x23, x22, [sp], #0x30
0000000002e51a4c  c0035fd6  ret      
