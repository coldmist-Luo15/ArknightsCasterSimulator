; candidate: Torappu.FP.op_Implicit
; image=Torappu.Common.dll metadata_id=220523 token=0x600031e
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000009511c58  083ee8d2  mov      x8, #0x41f0000000000000
0000000009511c5c  0afeefd2  mov      x10, #0x7ff0000000000000
0000000009511c60  0101679e  fmov     d1, x8
0000000009511c64  0980589e  fcvtzs   x9, d0, #0x20
0000000009511c68  0008611e  fmul     d0, d0, d1
0000000009511c6c  4101679e  fmov     d1, x10
0000000009511c70  0020611e  fcmp     d0, d1
0000000009511c74  0800f0d2  mov      x8, #-0x8000000000000000
0000000009511c78  0001899a  csel     x0, x8, x9, eq
0000000009511c7c  c0035fd6  ret      
