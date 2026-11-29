; candidate: Torappu.Battle.WangStoneTriggerManager.ClearMark
; image=Assembly-CSharp.dll metadata_id=69013 token=0x6010d96
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002797eb8  ff0301d1  sub      sp, sp, #0x40
0000000002797ebc  f75b01a9  stp      x23, x22, [sp, #0x10]
0000000002797ec0  f55302a9  stp      x21, x20, [sp, #0x20]
0000000002797ec4  f37b03a9  stp      x19, x30, [sp, #0x30]
0000000002797ec8  b73705d0  adrp     x23, #0xce8d000
0000000002797ecc  76fd04b0  adrp     x22, #0xc744000
0000000002797ed0  e8127e39  ldrb     w8, [x23, #0xf84]
0000000002797ed4  d6fe46f9  ldr      x22, [x22, #0xdf8]
0000000002797ed8  f30302aa  mov      x19, x2
0000000002797edc  f403012a  mov      w20, w1
0000000002797ee0  f50300aa  mov      x21, x0
0000000002797ee4  c8000037  tbnz     w8, #0, #0x2797efc
0000000002797ee8  60fd04b0  adrp     x0, #0xc744000
0000000002797eec  00fc46f9  ldr      x0, [x0, #0xdf8]
0000000002797ef0  9c98ef97  bl       #0x237e160
0000000002797ef4  28008052  mov      w8, #1
0000000002797ef8  e8123e39  strb     w8, [x23, #0xf84]
0000000002797efc  c80240f9  ldr      x8, [x22]
0000000002797f00  ff0700f9  str      xzr, [sp, #8]
0000000002797f04  085d40f9  ldr      x8, [x8, #0xb8]
0000000002797f08  005d40f9  ldr      x0, [x8, #0xb8]
0000000002797f0c  e00000b4  cbz      x0, #0x2797f28
0000000002797f10  e10315aa  mov      x1, x21
0000000002797f14  e203142a  mov      w2, w20
0000000002797f18  e30313aa  mov      x3, x19
0000000002797f1c  e4031faa  mov      x4, xzr
0000000002797f20  43caa194  bl       #0x500a82c ; XLua.DelegateBridge.__Gen_Delegate_Imp3221
0000000002797f24  0a000014  b        #0x2797f4c
0000000002797f28  e2230091  add      x2, sp, #8
0000000002797f2c  e00315aa  mov      x0, x21
0000000002797f30  e103142a  mov      w1, w20
0000000002797f34  e6edff97  bl       #0x27936cc ; Torappu.Battle.WangStoneTriggerManager._TryGetStoneMap
0000000002797f38  a0000036  tbz      w0, #0, #0x2797f4c
0000000002797f3c  e00740f9  ldr      x0, [sp, #8]
0000000002797f40  000100b4  cbz      x0, #0x2797f60
0000000002797f44  e10313aa  mov      x1, x19
0000000002797f48  dbf0ff97  bl       #0x27942b4 ; .StoneTriggerMap.ClearExplodedStones
0000000002797f4c  f37b43a9  ldp      x19, x30, [sp, #0x30]
0000000002797f50  f55342a9  ldp      x21, x20, [sp, #0x20]
0000000002797f54  f75b41a9  ldp      x23, x22, [sp, #0x10]
0000000002797f58  ff030191  add      sp, sp, #0x40
0000000002797f5c  c0035fd6  ret      
0000000002797f60  c998ef97  bl       #0x237e284
