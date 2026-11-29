; candidate: UnityEngine.Time.set_timeScale
; image=UnityEngine.CoreModule.dll metadata_id=273180 token=0x6000b49
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
00000000097ab6e4  e80f1efc  str      d8, [sp, #-0x20]!
00000000097ab6e8  f37b01a9  stp      x19, x30, [sp, #0x10]
00000000097ab6ec  d3b80190  adrp     x19, #0xcec3000
00000000097ab6f0  60fe44f9  ldr      x0, [x19, #0x9f8]
00000000097ab6f4  081ca04e  mov      v8.16b, v0.16b
00000000097ab6f8  a00000b5  cbnz     x0, #0x97ab70c
00000000097ab6fc  c02500b0  adrp     x0, #0x9c64000
00000000097ab700  00cc2591  add      x0, x0, #0x973
00000000097ab704  884a2f96  bl       #0x237e124
00000000097ab708  60fe04f9  str      x0, [x19, #0x9f8]
00000000097ab70c  f37b41a9  ldp      x19, x30, [sp, #0x10]
00000000097ab710  001da84e  mov      v0.16b, v8.16b
00000000097ab714  e80742fc  ldr      d8, [sp], #0x20
00000000097ab718  00001fd6  br       x0
