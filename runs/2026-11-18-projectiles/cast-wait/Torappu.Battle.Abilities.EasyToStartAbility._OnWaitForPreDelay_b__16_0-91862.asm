; candidate: Torappu.Battle.Abilities.EasyToStartAbility.<OnWaitForPreDelay>b__16_0
; image=Assembly-CSharp.dll metadata_id=91862 token=0x60166d7
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002ea9e1c  f553bea9  stp      x21, x20, [sp, #-0x20]!
0000000002ea9e20  f37b01a9  stp      x19, x30, [sp, #0x10]
0000000002ea9e24  55ff04b0  adrp     x21, #0xce92000
0000000002ea9e28  34c00490  adrp     x20, #0xc6ad000
0000000002ea9e2c  a8865539  ldrb     w8, [x21, #0x561]
0000000002ea9e30  946642f9  ldr      x20, [x20, #0x4c8]
0000000002ea9e34  f30300aa  mov      x19, x0
0000000002ea9e38  28010037  tbnz     w8, #0, #0x2ea9e5c
0000000002ea9e3c  20c00490  adrp     x0, #0xc6ad000
0000000002ea9e40  006442f9  ldr      x0, [x0, #0x4c8]
0000000002ea9e44  c750d397  bl       #0x237e160
0000000002ea9e48  e0bb04b0  adrp     x0, #0xc626000
0000000002ea9e4c  00e442f9  ldr      x0, [x0, #0x5c8]
0000000002ea9e50  c450d397  bl       #0x237e160
0000000002ea9e54  28008052  mov      w8, #1
0000000002ea9e58  a8861539  strb     w8, [x21, #0x561]
0000000002ea9e5c  60864ea9  ldp      x0, x1, [x19, #0xe8]
0000000002ea9e60  820240f9  ldr      x2, [x20]
0000000002ea9e64  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002ea9e68  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002ea9e6c  965ed314  b        #0x63818c4
