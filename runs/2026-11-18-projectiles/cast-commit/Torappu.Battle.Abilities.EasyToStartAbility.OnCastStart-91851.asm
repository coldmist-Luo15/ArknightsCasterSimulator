; candidate: Torappu.Battle.Abilities.EasyToStartAbility.OnCastStart
; image=Assembly-CSharp.dll metadata_id=91851 token=0x60166cc
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002ea7054  f553bea9  stp      x21, x20, [sp, #-0x20]!
0000000002ea7058  f37b01a9  stp      x19, x30, [sp, #0x10]
0000000002ea705c  54ff04f0  adrp     x20, #0xce92000
0000000002ea7060  15c004f0  adrp     x21, #0xc6aa000
0000000002ea7064  885e5539  ldrb     w8, [x20, #0x557]
0000000002ea7068  b52647f9  ldr      x21, [x21, #0xe48]
0000000002ea706c  f30300aa  mov      x19, x0
0000000002ea7070  c8000037  tbnz     w8, #0, #0x2ea7088
0000000002ea7074  00c004f0  adrp     x0, #0xc6aa000
0000000002ea7078  002447f9  ldr      x0, [x0, #0xe48]
0000000002ea707c  395cd397  bl       #0x237e160
0000000002ea7080  28008052  mov      w8, #1
0000000002ea7084  885e1539  strb     w8, [x20, #0x557]
0000000002ea7088  a80240f9  ldr      x8, [x21]
0000000002ea708c  085d40f9  ldr      x8, [x8, #0xb8]
0000000002ea7090  000940f9  ldr      x0, [x8, #0x10]
0000000002ea7094  c00000b4  cbz      x0, #0x2ea70ac
0000000002ea7098  e10313aa  mov      x1, x19
0000000002ea709c  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002ea70a0  e2031faa  mov      x2, xzr
0000000002ea70a4  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002ea70a8  71c57e14  b        #0x4e5866c ; XLua.DelegateBridge.__Gen_Delegate_Imp27
0000000002ea70ac  e00313aa  mov      x0, x19
0000000002ea70b0  e1031faa  mov      x1, xzr
0000000002ea70b4  05c7da97  bl       #0x2558cc8 ; Torappu.Battle.AbilityStandard.OnCastStart
0000000002ea70b8  88be0490  adrp     x8, #0xc677000
0000000002ea70bc  086943f9  ldr      x8, [x8, #0x6d0]
0000000002ea70c0  08014039  ldrb     w8, [x8]
0000000002ea70c4  68000034  cbz      w8, #0x2ea70d0
0000000002ea70c8  600240f9  ldr      x0, [x19]
0000000002ea70cc  c58ad497  bl       #0x23c9be0
0000000002ea70d0  680240f9  ldr      x8, [x19]
0000000002ea70d4  e00313aa  mov      x0, x19
0000000002ea70d8  09d143f9  ldr      x9, [x8, #0x7a0]
0000000002ea70dc  01d543f9  ldr      x1, [x8, #0x7a8]
0000000002ea70e0  20013fd6  blr      x9
0000000002ea70e4  609200f9  str      x0, [x19, #0x120]
0000000002ea70e8  f37b41a9  ldp      x19, x30, [sp, #0x10]
0000000002ea70ec  f553c2a8  ldp      x21, x20, [sp], #0x20
0000000002ea70f0  c0035fd6  ret      
