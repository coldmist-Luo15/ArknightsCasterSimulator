; candidate: Torappu.FP.AsInt
; image=Torappu.Common.dll metadata_id=220529 token=0x6000324
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
000000000950fee8  f553bea9  stp      x21, x20, [sp, #-0x20]!
000000000950feec  f37b01a9  stp      x19, x30, [sp, #0x10]
000000000950fef0  95cd0190  adrp     x21, #0xcebf000
000000000950fef4  548a01b0  adrp     x20, #0xc658000
000000000950fef8  a8465439  ldrb     w8, [x21, #0x511]
000000000950fefc  94f643f9  ldr      x20, [x20, #0x7e8]
000000000950ff00  f30300aa  mov      x19, x0
000000000950ff04  c8000037  tbnz     w8, #0, #0x950ff1c
000000000950ff08  408a01b0  adrp     x0, #0xc658000
000000000950ff0c  00f443f9  ldr      x0, [x0, #0x7e8]
000000000950ff10  94b83996  bl       #0x237e160
000000000950ff14  28008052  mov      w8, #1
000000000950ff18  a8461439  strb     w8, [x21, #0x511]
000000000950ff1c  800240f9  ldr      x0, [x20]
000000000950ff20  730240f9  ldr      x19, [x19]
000000000950ff24  08e040b9  ldr      w8, [x0, #0xe0]
000000000950ff28  48000035  cbnz     w8, #0x950ff30
000000000950ff2c  cdb83996  bl       #0x237e260
000000000950ff30  60fe60d3  lsr      x0, x19, #0x20
000000000950ff34  f37b41a9  ldp      x19, x30, [sp, #0x10]
000000000950ff38  f553c2a8  ldp      x21, x20, [sp], #0x20
000000000950ff3c  c0035fd6  ret      
