; candidate: Torappu.Battle.WangS3CastSkillWithLimitTimes.OnSkillEnd
; image=Assembly-CSharp.dll metadata_id=73246 token=0x6011e1f
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002905ce0  f553bea9  stp      x21, x20, [sp, #-0x20]!
0000000002905ce4  f37b01a9  stp      x19, x30, [sp, #0x10]
0000000002905ce8  542c05b0  adrp     x20, #0xce8e000
0000000002905cec  15ee04d0  adrp     x21, #0xc6c7000
0000000002905cf0  88467139  ldrb     w8, [x20, #0xc51]
0000000002905cf4  b5d643f9  ldr      x21, [x21, #0x7a8]
0000000002905cf8  f30300aa  mov      x19, x0
0000000002905cfc  28010037  tbnz     w8, #0, #0x2905d20
0000000002905d00  c0ec04b0  adrp     x0, #0xc69e000
0000000002905d04  00b042f9  ldr      x0, [x0, #0x560]
0000000002905d08  16e1e997  bl       #0x237e160
0000000002905d0c  00ee04d0  adrp     x0, #0xc6c7000
0000000002905d10  00d443f9  ldr      x0, [x0, #0x7a8]
0000000002905d14  13e1e997  bl       #0x237e160
0000000002905d18  28008052  mov      w8, #1
0000000002905d1c  88463139  strb     w8, [x20, #0xc51]
0000000002905d20  a80240f9  ldr      x8, [x21]
0000000002905d24  085d40f9  ldr      x8, [x8, #0xb8]
0000000002905d28  001540f9  ldr      x0, [x8, #0x28]
0000000002905d2c  c00000b4  cbz      x0, #0x2905d44
0000000002905d30  e10313aa  mov      x1, x19
0000000002905d34  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002905d38  e2031faa  mov      x2, xzr
0000000002905d3c  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002905d40  4b4a9514  b        #0x4e5866c ; XLua.DelegateBridge.__Gen_Delegate_Imp27
0000000002905d44  d4ec04b0  adrp     x20, #0xc69e000
0000000002905d48  94b242f9  ldr      x20, [x20, #0x560]
0000000002905d4c  e00313aa  mov      x0, x19
0000000002905d50  e1031faa  mov      x1, xzr
0000000002905d54  ab8dff97  bl       #0x28e9400 ; Torappu.Battle.BasicSkill.OnSkillEnd
0000000002905d58  800240f9  ldr      x0, [x20]
0000000002905d5c  74ca40f9  ldr      x20, [x19, #0x190]
0000000002905d60  08e040b9  ldr      w8, [x0, #0xe0]
0000000002905d64  48000035  cbnz     w8, #0x2905d6c
0000000002905d68  3ee1e997  bl       #0x237e260
0000000002905d6c  e00314aa  mov      x0, x20
0000000002905d70  e1031faa  mov      x1, xzr
0000000002905d74  e2031faa  mov      x2, xzr
0000000002905d78  d869ba95  bl       #0x97a04d8 ; UnityEngine.Object.op_Inequality
0000000002905d7c  e0000036  tbz      w0, #0, #0x2905d98
0000000002905d80  60ca40f9  ldr      x0, [x19, #0x190]
0000000002905d84  000100b4  cbz      x0, #0x2905da4
0000000002905d88  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002905d8c  e1031faa  mov      x1, xzr
0000000002905d90  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002905d94  a55b1814  b        #0x2f1cc28 ; Torappu.Battle.Abilities.WangVisualStoneCtrlAbility.ClearAllPendingRequests
0000000002905d98  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002905d9c  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002905da0  c0035fd6  ret      
0000000002905da4  38e1e997  bl       #0x237e284
