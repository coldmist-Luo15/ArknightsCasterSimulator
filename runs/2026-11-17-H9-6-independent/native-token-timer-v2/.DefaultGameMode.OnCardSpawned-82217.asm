; candidate: .DefaultGameMode.OnCardSpawned
; image=Assembly-CSharp.dll metadata_id=82217 token=0x601412a
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002bbe86c  f75bbda9  stp      x23, x22, [sp, #-0x30]!
0000000002bbe870  f55301a9  stp      x21, x20, [sp, #0x10]
0000000002bbe874  f37b02a9  stp      x19, x30, [sp, #0x20]
0000000002bbe878  961605d0  adrp     x22, #0xce90000
0000000002bbe87c  17d60490  adrp     x23, #0xc67e000
0000000002bbe880  c8426139  ldrb     w8, [x22, #0x850]
0000000002bbe884  f7fa47f9  ldr      x23, [x23, #0xff0]
0000000002bbe888  f503022a  mov      w21, w2
0000000002bbe88c  f30301aa  mov      x19, x1
0000000002bbe890  f40300aa  mov      x20, x0
0000000002bbe894  c8000037  tbnz     w8, #0, #0x2bbe8ac
0000000002bbe898  00d60490  adrp     x0, #0xc67e000
0000000002bbe89c  00f847f9  ldr      x0, [x0, #0xff0]
0000000002bbe8a0  30fede97  bl       #0x237e160
0000000002bbe8a4  28008052  mov      w8, #1
0000000002bbe8a8  c8422139  strb     w8, [x22, #0x850]
0000000002bbe8ac  e80240f9  ldr      x8, [x23]
0000000002bbe8b0  085d40f9  ldr      x8, [x8, #0xb8]
0000000002bbe8b4  002941f9  ldr      x0, [x8, #0x250]
0000000002bbe8b8  200100b4  cbz      x0, #0x2bbe8dc
0000000002bbe8bc  a3020012  and      w3, w21, #1
0000000002bbe8c0  e10314aa  mov      x1, x20
0000000002bbe8c4  e20313aa  mov      x2, x19
0000000002bbe8c8  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002bbe8cc  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002bbe8d0  e4031faa  mov      x4, xzr
0000000002bbe8d4  f75bc3a8  ldp      x23, x22, [sp], #0x30
0000000002bbe8d8  52dc8a14  b        #0x4e75a20 ; XLua.DelegateBridge.__Gen_Delegate_Imp265
0000000002bbe8dc  f37b42a9  ldp      x19, x30, [sp, #0x20]
0000000002bbe8e0  f55341a9  ldp      x21, x20, [sp, #0x10]
0000000002bbe8e4  f75bc3a8  ldp      x23, x22, [sp], #0x30
0000000002bbe8e8  c0035fd6  ret      
