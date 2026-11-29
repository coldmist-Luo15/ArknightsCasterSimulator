; candidate: Torappu.FP.op_Multiply
; image=Torappu.Common.dll metadata_id=220494 token=0x6000301
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000009510260  087c4092  and      x8, x0, #0xffffffff
0000000009510264  297c4092  and      x9, x1, #0xffffffff
0000000009510268  2afc6093  asr      x10, x1, #0x20
000000000951026c  297d089b  mul      x9, x9, x8
0000000009510270  487d089b  mul      x8, x10, x8
0000000009510274  0afc6093  asr      x10, x0, #0x20
0000000009510278  0881498b  add      x8, x8, x9, lsr #32
000000000951027c  4021019b  madd     x0, x10, x1, x8
0000000009510280  c0035fd6  ret      
