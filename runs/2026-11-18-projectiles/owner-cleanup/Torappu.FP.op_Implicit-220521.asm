; candidate: Torappu.FP.op_Implicit
; image=Torappu.Common.dll metadata_id=220521 token=0x600031c
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
000000000950ffe8  08f0a952  mov      w8, #0x4f800000
000000000950ffec  0af0af52  mov      w10, #0x7f800000
000000000950fff0  0101271e  fmov     s1, w8
000000000950fff4  0980189e  fcvtzs   x9, s0, #0x20
000000000950fff8  0008211e  fmul     s0, s0, s1
000000000950fffc  4101271e  fmov     s1, w10
0000000009510000  0020211e  fcmp     s0, s1
0000000009510004  0800f0d2  mov      x8, #-0x8000000000000000
0000000009510008  0001899a  csel     x0, x8, x9, eq
000000000951000c  c0035fd6  ret      
