; candidate: Torappu.FP.op_Explicit
; image=Torappu.Common.dll metadata_id=220522 token=0x600031d
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000009511c44  08f0a552  mov      w8, #0x2f800000
0000000009511c48  0000229e  scvtf    s0, x0
0000000009511c4c  0101271e  fmov     s1, w8
0000000009511c50  0008211e  fmul     s0, s0, s1
0000000009511c54  c0035fd6  ret      
