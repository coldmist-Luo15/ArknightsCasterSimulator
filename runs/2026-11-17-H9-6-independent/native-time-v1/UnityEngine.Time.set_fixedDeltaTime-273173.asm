; candidate: UnityEngine.Time.set_fixedDeltaTime
; image=UnityEngine.CoreModule.dll metadata_id=273173 token=0x6000b42
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
00000000097ab59c  e80f1efc  str      d8, [sp, #-0x20]!
00000000097ab5a0  f37b01a9  stp      x19, x30, [sp, #0x10]
00000000097ab5a4  d3b80190  adrp     x19, #0xcec3000
00000000097ab5a8  60e244f9  ldr      x0, [x19, #0x9c0]
00000000097ab5ac  081ca04e  mov      v8.16b, v0.16b
00000000097ab5b0  a00000b5  cbnz     x0, #0x97ab5c4
00000000097ab5b4  c02500b0  adrp     x0, #0x9c64000
00000000097ab5b8  009c2091  add      x0, x0, #0x827
00000000097ab5bc  da4a2f96  bl       #0x237e124
00000000097ab5c0  60e204f9  str      x0, [x19, #0x9c0]
00000000097ab5c4  f37b41a9  ldp      x19, x30, [sp, #0x10]
00000000097ab5c8  001da84e  mov      v0.16b, v8.16b
00000000097ab5cc  e80742fc  ldr      d8, [sp], #0x20
00000000097ab5d0  00001fd6  br       x0
