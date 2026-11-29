; candidate: Torappu.FP.op_Explicit
; image=Torappu.Common.dll metadata_id=220524 token=0x600031f
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000009511c80  08bee7d2  mov      x8, #0x3df0000000000000
0000000009511c84  0000629e  scvtf    d0, x0
0000000009511c88  0101679e  fmov     d1, x8
0000000009511c8c  0008611e  fmul     d0, d0, d1
0000000009511c90  c0035fd6  ret      
