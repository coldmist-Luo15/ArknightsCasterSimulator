; candidate: UnityEngine.Time.get_fixedDeltaTime
; image=UnityEngine.CoreModule.dll metadata_id=273172 token=0x6000b41
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
00000000097ab574  f37bbfa9  stp      x19, x30, [sp, #-0x10]!
00000000097ab578  d3b80190  adrp     x19, #0xcec3000
00000000097ab57c  60de44f9  ldr      x0, [x19, #0x9b8]
00000000097ab580  a00000b5  cbnz     x0, #0x97ab594
00000000097ab584  c02500b0  adrp     x0, #0x9c64000
00000000097ab588  00002091  add      x0, x0, #0x800
00000000097ab58c  e64a2f96  bl       #0x237e124
00000000097ab590  60de04f9  str      x0, [x19, #0x9b8]
00000000097ab594  f37bc1a8  ldp      x19, x30, [sp], #0x10
00000000097ab598  00001fd6  br       x0
