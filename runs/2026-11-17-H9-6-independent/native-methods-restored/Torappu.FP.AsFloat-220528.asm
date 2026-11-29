; candidate: Torappu.FP.AsFloat
; image=Torappu.Common.dll metadata_id=220528 token=0x6000323
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
000000000950fe14  f553bea9  stp      x21, x20, [sp, #-0x20]!
000000000950fe18  f37b01a9  stp      x19, x30, [sp, #0x10]
000000000950fe1c  95cd0190  adrp     x21, #0xcebf000
000000000950fe20  548a01b0  adrp     x20, #0xc658000
000000000950fe24  a8425439  ldrb     w8, [x21, #0x510]
000000000950fe28  94f643f9  ldr      x20, [x20, #0x7e8]
000000000950fe2c  f30300aa  mov      x19, x0
000000000950fe30  c8000037  tbnz     w8, #0, #0x950fe48
000000000950fe34  408a01b0  adrp     x0, #0xc658000
000000000950fe38  00f443f9  ldr      x0, [x0, #0x7e8]
000000000950fe3c  c9b83996  bl       #0x237e160
000000000950fe40  28008052  mov      w8, #1
000000000950fe44  a8421439  strb     w8, [x21, #0x510]
000000000950fe48  800240f9  ldr      x0, [x20]
000000000950fe4c  730240f9  ldr      x19, [x19]
000000000950fe50  08e040b9  ldr      w8, [x0, #0xe0]
000000000950fe54  48000035  cbnz     w8, #0x950fe5c
000000000950fe58  02b93996  bl       #0x237e260
000000000950fe5c  6002229e  scvtf    s0, x19
000000000950fe60  f37b41a9  ldp      x19, x30, [sp, #0x10]
000000000950fe64  08f0a552  mov      w8, #0x2f800000
000000000950fe68  0101271e  fmov     s1, w8
000000000950fe6c  0008211e  fmul     s0, s0, s1
000000000950fe70  f553c2a8  ldp      x21, x20, [sp], #0x20
000000000950fe74  c0035fd6  ret      
