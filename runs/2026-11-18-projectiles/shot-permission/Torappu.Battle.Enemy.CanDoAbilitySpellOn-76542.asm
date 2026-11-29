; candidate: Torappu.Battle.Enemy.CanDoAbilitySpellOn
; image=Assembly-CSharp.dll metadata_id=76542 token=0x6012aff
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002a13e2c  f75bbda9  stp      x23, x22, [sp, #-0x30]!
0000000002a13e30  f55301a9  stp      x21, x20, [sp, #0x10]
0000000002a13e34  f37b02a9  stp      x19, x30, [sp, #0x20]
0000000002a13e38  f7230590  adrp     x23, #0xce8f000
0000000002a13e3c  56e804b0  adrp     x22, #0xc71c000
0000000002a13e40  e80a5d39  ldrb     w8, [x23, #0x742]
0000000002a13e44  d64646f9  ldr      x22, [x22, #0xc88]
0000000002a13e48  f30302aa  mov      x19, x2
0000000002a13e4c  f40301aa  mov      x20, x1
0000000002a13e50  f50300aa  mov      x21, x0
0000000002a13e54  28010037  tbnz     w8, #0, #0x2a13e78
0000000002a13e58  40e804b0  adrp     x0, #0xc71c000
0000000002a13e5c  004446f9  ldr      x0, [x0, #0xc88]
0000000002a13e60  c0a8e597  bl       #0x237e160
0000000002a13e64  40e404f0  adrp     x0, #0xc69e000
0000000002a13e68  00b042f9  ldr      x0, [x0, #0x560]
0000000002a13e6c  bda8e597  bl       #0x237e160
0000000002a13e70  28008052  mov      w8, #1
0000000002a13e74  e80a1d39  strb     w8, [x23, #0x742]
0000000002a13e78  c00240f9  ldr      x0, [x22]
0000000002a13e7c  08e040b9  ldr      w8, [x0, #0xe0]
0000000002a13e80  68000035  cbnz     w8, #0x2a13e8c
0000000002a13e84  f7a8e597  bl       #0x237e260
0000000002a13e88  c00240f9  ldr      x0, [x22]
0000000002a13e8c  085c40f9  ldr      x8, [x0, #0xb8]
0000000002a13e90  002944f9  ldr      x0, [x8, #0x850]
0000000002a13e94  200100b4  cbz      x0, #0x2a13eb8
0000000002a13e98  e10315aa  mov      x1, x21
0000000002a13e9c  e20314aa  mov      x2, x20
0000000002a13ea0  e30313aa  mov      x3, x19
0000000002a13ea4  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002a13ea8  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002a13eac  e4031faa  mov      x4, xzr
0000000002a13eb0  f75bc3a8  ldp      x23, x22, [sp], #0x30
0000000002a13eb4  1f8c9714  b        #0x4ff6f30 ; XLua.DelegateBridge.__Gen_Delegate_Imp3077
0000000002a13eb8  48e404f0  adrp     x8, #0xc69e000
0000000002a13ebc  08b142f9  ldr      x8, [x8, #0x560]
0000000002a13ec0  000140f9  ldr      x0, [x8]
0000000002a13ec4  08e040b9  ldr      w8, [x0, #0xe0]
0000000002a13ec8  48000035  cbnz     w8, #0x2a13ed0
0000000002a13ecc  e5a8e597  bl       #0x237e260
0000000002a13ed0  e00314aa  mov      x0, x20
0000000002a13ed4  e1031faa  mov      x1, xzr
0000000002a13ed8  e2031faa  mov      x2, xzr
0000000002a13edc  7f31b695  bl       #0x97a04d8
0000000002a13ee0  00040036  tbz      w0, #0, #0x2a13f60
0000000002a13ee4  f40400b4  cbz      x20, #0x2a13f80
0000000002a13ee8  28e30490  adrp     x8, #0xc677000
0000000002a13eec  086943f9  ldr      x8, [x8, #0x6d0]
0000000002a13ef0  08014039  ldrb     w8, [x8]
0000000002a13ef4  68000034  cbz      w8, #0x2a13f00
0000000002a13ef8  800240f9  ldr      x0, [x20]
0000000002a13efc  39d7e697  bl       #0x23c9be0
0000000002a13f00  880240f9  ldr      x8, [x20]
0000000002a13f04  e00314aa  mov      x0, x20
0000000002a13f08  097141f9  ldr      x9, [x8, #0x2e0]
0000000002a13f0c  017541f9  ldr      x1, [x8, #0x2e8]
0000000002a13f10  20013fd6  blr      x9
0000000002a13f14  60020037  tbnz     w0, #0, #0x2a13f60
0000000002a13f18  e00314aa  mov      x0, x20
0000000002a13f1c  e1031faa  mov      x1, xzr
0000000002a13f20  e0edec97  bl       #0x254f6a0 ; Torappu.Battle.Ability.get_familyGroup
0000000002a13f24  61008052  mov      w1, #3
0000000002a13f28  e2031faa  mov      x2, xzr
0000000002a13f2c  689fac95  bl       #0x953bccc ; Torappu.Misc.IndexBelongToBinaryMask
0000000002a13f30  80010036  tbz      w0, #0, #0x2a13f60
0000000002a13f34  e00315aa  mov      x0, x21
0000000002a13f38  e1031faa  mov      x1, xzr
0000000002a13f3c  a46ff197  bl       #0x266fdcc ; Torappu.Battle.Entity.get_isPalsy
0000000002a13f40  00010036  tbz      w0, #0, #0x2a13f60
0000000002a13f44  88008052  mov      w8, #4
0000000002a13f48  680200b9  str      w8, [x19]
0000000002a13f4c  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002a13f50  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002a13f54  e0031f2a  mov      w0, wzr
0000000002a13f58  f75bc3a8  ldp      x23, x22, [sp], #0x30
0000000002a13f5c  c0035fd6  ret      
0000000002a13f60  e00315aa  mov      x0, x21
0000000002a13f64  e10314aa  mov      x1, x20
0000000002a13f68  e20313aa  mov      x2, x19
0000000002a13f6c  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002a13f70  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002a13f74  e3031faa  mov      x3, xzr
0000000002a13f78  f75bc3a8  ldp      x23, x22, [sp], #0x30
0000000002a13f7c  12b1f117  b        #0x26803c4 ; Torappu.Battle.Entity.CanDoAbilitySpellOn
0000000002a13f80  c1a8e597  bl       #0x237e284
