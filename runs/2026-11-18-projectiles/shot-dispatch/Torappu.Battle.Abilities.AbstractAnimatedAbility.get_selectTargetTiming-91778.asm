; candidate: Torappu.Battle.Abilities.AbstractAnimatedAbility.get_selectTargetTiming
; image=Assembly-CSharp.dll metadata_id=91778 token=0x6016683
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002ea6410  f553bea9  stp      x21, x20, [sp, #-0x20]!
0000000002ea6414  f37b01a9  stp      x19, x30, [sp, #0x10]
0000000002ea6418  74ff0490  adrp     x20, #0xce92000
0000000002ea641c  35bb04d0  adrp     x21, #0xc60c000
0000000002ea6420  888e5439  ldrb     w8, [x20, #0x523]
0000000002ea6424  b55644f9  ldr      x21, [x21, #0x8a8]
0000000002ea6428  f30300aa  mov      x19, x0
0000000002ea642c  c8000037  tbnz     w8, #0, #0x2ea6444
0000000002ea6430  20bb04d0  adrp     x0, #0xc60c000
0000000002ea6434  005444f9  ldr      x0, [x0, #0x8a8]
0000000002ea6438  4a5fd397  bl       #0x237e160
0000000002ea643c  28008052  mov      w8, #1
0000000002ea6440  888e1439  strb     w8, [x20, #0x523]
0000000002ea6444  a80240f9  ldr      x8, [x21]
0000000002ea6448  085d40f9  ldr      x8, [x8, #0xb8]
0000000002ea644c  002940f9  ldr      x0, [x8, #0x50]
0000000002ea6450  c00000b4  cbz      x0, #0x2ea6468
0000000002ea6454  e10313aa  mov      x1, x19
0000000002ea6458  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002ea645c  e2031faa  mov      x2, xzr
0000000002ea6460  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002ea6464  31508414  b        #0x4fba528 ; XLua.DelegateBridge.__Gen_Delegate_Imp2650
0000000002ea6468  603e41b9  ldr      w0, [x19, #0x13c]
0000000002ea646c  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002ea6470  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002ea6474  c0035fd6  ret      
