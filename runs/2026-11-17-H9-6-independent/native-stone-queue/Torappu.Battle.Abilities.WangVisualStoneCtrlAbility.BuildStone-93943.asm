; candidate: Torappu.Battle.Abilities.WangVisualStoneCtrlAbility.BuildStone
; image=Assembly-CSharp.dll metadata_id=93943 token=0x6016ef8
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002f1d114  fc0f1af8  str      x28, [sp, #-0x60]!
0000000002f1d118  fb6b01a9  stp      x27, x26, [sp, #0x10]
0000000002f1d11c  f96302a9  stp      x25, x24, [sp, #0x20]
0000000002f1d120  f75b03a9  stp      x23, x22, [sp, #0x30]
0000000002f1d124  f55304a9  stp      x21, x20, [sp, #0x40]
0000000002f1d128  f37b05a9  stp      x19, x30, [sp, #0x50]
0000000002f1d12c  b7fb04b0  adrp     x23, #0xce92000
0000000002f1d130  d8bc04d0  adrp     x24, #0xc6b7000
0000000002f1d134  e8b66a39  ldrb     w8, [x23, #0xaad]
0000000002f1d138  18d340f9  ldr      x24, [x24, #0x1a0]
0000000002f1d13c  f40303aa  mov      x20, x3
0000000002f1d140  f60302aa  mov      x22, x2
0000000002f1d144  f50301aa  mov      x21, x1
0000000002f1d148  f30300aa  mov      x19, x0
0000000002f1d14c  c8030037  tbnz     w8, #0, #0x2f1d1c4
0000000002f1d150  40ba04d0  adrp     x0, #0xc667000
0000000002f1d154  00d041f9  ldr      x0, [x0, #0x3a0]
0000000002f1d158  0284d197  bl       #0x237e160
0000000002f1d15c  e0b804f0  adrp     x0, #0xc63c000
0000000002f1d160  008040f9  ldr      x0, [x0, #0x100]
0000000002f1d164  ff83d197  bl       #0x237e160
0000000002f1d168  20c004d0  adrp     x0, #0xc723000
0000000002f1d16c  00e840f9  ldr      x0, [x0, #0x1d0]
0000000002f1d170  fc83d197  bl       #0x237e160
0000000002f1d174  c0b604b0  adrp     x0, #0xc5f6000
0000000002f1d178  001c43f9  ldr      x0, [x0, #0x638]
0000000002f1d17c  f983d197  bl       #0x237e160
0000000002f1d180  00bc04b0  adrp     x0, #0xc69e000
0000000002f1d184  00b042f9  ldr      x0, [x0, #0x560]
0000000002f1d188  f683d197  bl       #0x237e160
0000000002f1d18c  20ba04b0  adrp     x0, #0xc662000
0000000002f1d190  008c46f9  ldr      x0, [x0, #0xd18]
0000000002f1d194  f383d197  bl       #0x237e160
0000000002f1d198  c0bc04d0  adrp     x0, #0xc6b7000
0000000002f1d19c  00d040f9  ldr      x0, [x0, #0x1a0]
0000000002f1d1a0  f083d197  bl       #0x237e160
0000000002f1d1a4  20b904d0  adrp     x0, #0xc643000
0000000002f1d1a8  006046f9  ldr      x0, [x0, #0xcc0]
0000000002f1d1ac  ed83d197  bl       #0x237e160
0000000002f1d1b0  00bf04d0  adrp     x0, #0xc6ff000
0000000002f1d1b4  004440f9  ldr      x0, [x0, #0x88]
0000000002f1d1b8  ea83d197  bl       #0x237e160
0000000002f1d1bc  28008052  mov      w8, #1
0000000002f1d1c0  e8b62a39  strb     w8, [x23, #0xaad]
0000000002f1d1c4  080340f9  ldr      x8, [x24]
0000000002f1d1c8  085d40f9  ldr      x8, [x8, #0xb8]
0000000002f1d1cc  002140f9  ldr      x0, [x8, #0x40]
0000000002f1d1d0  a00100b4  cbz      x0, #0x2f1d204
0000000002f1d1d4  e10313aa  mov      x1, x19
0000000002f1d1d8  e20315aa  mov      x2, x21
0000000002f1d1dc  e30316aa  mov      x3, x22
0000000002f1d1e0  e40314aa  mov      x4, x20
0000000002f1d1e4  f37b45a9  ldp      x19, x30, [sp, #0x50]
0000000002f1d1e8  f55344a9  ldp      x21, x20, [sp, #0x40]
0000000002f1d1ec  f75b43a9  ldp      x23, x22, [sp, #0x30]
0000000002f1d1f0  f96342a9  ldp      x25, x24, [sp, #0x20]
0000000002f1d1f4  fb6b41a9  ldp      x27, x26, [sp, #0x10]
0000000002f1d1f8  e5031faa  mov      x5, xzr
0000000002f1d1fc  fc0746f8  ldr      x28, [sp], #0x60
0000000002f1d200  9c728614  b        #0x50b9c70 ; XLua.DelegateBridge.__Gen_Delegate_Imp4456
0000000002f1d204  df020039  strb     wzr, [x22]
0000000002f1d208  9f020039  strb     wzr, [x20]
0000000002f1d20c  600a41f9  ldr      x0, [x19, #0x210]
0000000002f1d210  401300b4  cbz      x0, #0x2f1d478
0000000002f1d214  e1031faa  mov      x1, xzr
0000000002f1d218  96cbd897  bl       #0x2550070 ; Torappu.Battle.Ability.get_isCasting
0000000002f1d21c  60000036  tbz      w0, #0, #0x2f1d228
0000000002f1d220  e0031f2a  mov      w0, wzr
0000000002f1d224  8e000014  b        #0x2f1d45c
0000000002f1d228  951200b4  cbz      x21, #0x2f1d478
0000000002f1d22c  19bc04b0  adrp     x25, #0xc69e000
0000000002f1d230  39b342f9  ldr      x25, [x25, #0x560]
0000000002f1d234  b8d24039  ldrb     w24, [x21, #0x34]
0000000002f1d238  bc6e4229  ldp      w28, w27, [x21, #0x10]
0000000002f1d23c  771241f9  ldr      x23, [x19, #0x220]
0000000002f1d240  200340f9  ldr      x0, [x25]
0000000002f1d244  08e040b9  ldr      w8, [x0, #0xe0]
0000000002f1d248  48000035  cbnz     w8, #0x2f1d250
0000000002f1d24c  0584d197  bl       #0x237e260
0000000002f1d250  e00317aa  mov      x0, x23
0000000002f1d254  e1031faa  mov      x1, xzr
0000000002f1d258  e2031faa  mov      x2, xzr
0000000002f1d25c  9f0ca295  bl       #0x97a04d8
0000000002f1d260  daba04d0  adrp     x26, #0xc677000
0000000002f1d264  5a6b43f9  ldr      x26, [x26, #0x6d0]
0000000002f1d268  58040035  cbnz     w24, #0x2f1d2f0
0000000002f1d26c  20040036  tbz      w0, #0, #0x2f1d2f0
0000000002f1d270  601241f9  ldr      x0, [x19, #0x220]
0000000002f1d274  201000b4  cbz      x0, #0x2f1d478
0000000002f1d278  81000094  bl       #0x2f1d47c ; Torappu.Battle.Abilities.AbilityEventCounter.get_remainingCount
0000000002f1d27c  1f040071  cmp      w0, #1
0000000002f1d280  ab0c0054  b.lt     #0x2f1d414
0000000002f1d284  c8b604b0  adrp     x8, #0xc5f6000
0000000002f1d288  081d43f9  ldr      x8, [x8, #0x638]
0000000002f1d28c  77e20891  add      x23, x19, #0x238
0000000002f1d290  e00317aa  mov      x0, x23
0000000002f1d294  010140f9  ldr      x1, [x8]
0000000002f1d298  a7622f95  bl       #0x7af5d34
0000000002f1d29c  a0020036  tbz      w0, #0, #0x2f1d2f0
0000000002f1d2a0  28c004d0  adrp     x8, #0xc723000
0000000002f1d2a4  08e940f9  ldr      x8, [x8, #0x1d0]
0000000002f1d2a8  e00317aa  mov      x0, x23
0000000002f1d2ac  010140f9  ldr      x1, [x8]
0000000002f1d2b0  24642f95  bl       #0x7af6340
0000000002f1d2b4  200e00b4  cbz      x0, #0x2f1d478
0000000002f1d2b8  e1031faa  mov      x1, xzr
0000000002f1d2bc  7552ea97  bl       #0x29b1c90 ; Torappu.Battle.Character.get_skill
0000000002f1d2c0  c00d00b4  cbz      x0, #0x2f1d478
0000000002f1d2c4  48034039  ldrb     w8, [x26]
0000000002f1d2c8  f70300aa  mov      x23, x0
0000000002f1d2cc  68000034  cbz      w8, #0x2f1d2d8
0000000002f1d2d0  e00240f9  ldr      x0, [x23]
0000000002f1d2d4  43b2d297  bl       #0x23c9be0
0000000002f1d2d8  e80240f9  ldr      x8, [x23]
0000000002f1d2dc  e00317aa  mov      x0, x23
0000000002f1d2e0  097141f9  ldr      x9, [x8, #0x2e0]
0000000002f1d2e4  017541f9  ldr      x1, [x8, #0x2e8]
0000000002f1d2e8  20013fd6  blr      x9
0000000002f1d2ec  40090036  tbz      w0, #0, #0x2f1d414
0000000002f1d2f0  600a41f9  ldr      x0, [x19, #0x210]
0000000002f1d2f4  200c00b4  cbz      x0, #0x2f1d478
0000000002f1d2f8  e1031faa  mov      x1, xzr
0000000002f1d2fc  b3c6d897  bl       #0x254edc8 ; Torappu.Battle.Ability.get_blackboard
0000000002f1d300  c00b00b4  cbz      x0, #0x2f1d478
0000000002f1d304  08bf04d0  adrp     x8, #0xc6ff000
0000000002f1d308  084540f9  ldr      x8, [x8, #0x88]
0000000002f1d30c  8003221e  scvtf    s0, w28
0000000002f1d310  e2031faa  mov      x2, xzr
0000000002f1d314  010140f9  ldr      x1, [x8]
0000000002f1d318  a5574b94  bl       #0x41f31ac ; Torappu.Blackboard.Assign
0000000002f1d31c  600a41f9  ldr      x0, [x19, #0x210]
0000000002f1d320  c00a00b4  cbz      x0, #0x2f1d478
0000000002f1d324  e1031faa  mov      x1, xzr
0000000002f1d328  a8c6d897  bl       #0x254edc8 ; Torappu.Battle.Ability.get_blackboard
0000000002f1d32c  600a00b4  cbz      x0, #0x2f1d478
0000000002f1d330  28b904d0  adrp     x8, #0xc643000
0000000002f1d334  086146f9  ldr      x8, [x8, #0xcc0]
0000000002f1d338  56ba04d0  adrp     x22, #0xc667000
0000000002f1d33c  6003221e  scvtf    s0, w27
0000000002f1d340  e2031faa  mov      x2, xzr
0000000002f1d344  010140f9  ldr      x1, [x8]
0000000002f1d348  d6d241f9  ldr      x22, [x22, #0x3a0]
0000000002f1d34c  98574b94  bl       #0x41f31ac ; Torappu.Blackboard.Assign
0000000002f1d350  c00240f9  ldr      x0, [x22]
0000000002f1d354  750a41f9  ldr      x21, [x19, #0x210]
0000000002f1d358  c783d197  bl       #0x237e274
0000000002f1d35c  e00800b4  cbz      x0, #0x2f1d478
0000000002f1d360  28ba04b0  adrp     x8, #0xc662000
0000000002f1d364  088d46f9  ldr      x8, [x8, #0xd18]
0000000002f1d368  e10313aa  mov      x1, x19
0000000002f1d36c  e3031faa  mov      x3, xzr
0000000002f1d370  f60300aa  mov      x22, x0
0000000002f1d374  020140f9  ldr      x2, [x8]
0000000002f1d378  a7d8d897  bl       #0x2553614 ; .FinishCallbackDelegate..ctor
0000000002f1d37c  f50700b4  cbz      x21, #0x2f1d478
0000000002f1d380  48034039  ldrb     w8, [x26]
0000000002f1d384  68000034  cbz      w8, #0x2f1d390
0000000002f1d388  a00240f9  ldr      x0, [x21]
0000000002f1d38c  15b2d297  bl       #0x23c9be0
0000000002f1d390  a80240f9  ldr      x8, [x21]
0000000002f1d394  22008052  mov      w2, #1
0000000002f1d398  e00315aa  mov      x0, x21
0000000002f1d39c  e10316aa  mov      x1, x22
0000000002f1d3a0  09b141f9  ldr      x9, [x8, #0x360]
0000000002f1d3a4  03b541f9  ldr      x3, [x8, #0x368]
0000000002f1d3a8  20013fd6  blr      x9
0000000002f1d3ac  e803202a  mvn      w8, w0
0000000002f1d3b0  08010012  and      w8, w8, #1
0000000002f1d3b4  88020039  strb     w8, [x20]
0000000002f1d3b8  200340f9  ldr      x0, [x25]
0000000002f1d3bc  751241f9  ldr      x21, [x19, #0x220]
0000000002f1d3c0  08e040b9  ldr      w8, [x0, #0xe0]
0000000002f1d3c4  48000035  cbnz     w8, #0x2f1d3cc
0000000002f1d3c8  a683d197  bl       #0x237e260
0000000002f1d3cc  e00315aa  mov      x0, x21
0000000002f1d3d0  e1031faa  mov      x1, xzr
0000000002f1d3d4  e2031faa  mov      x2, xzr
0000000002f1d3d8  400ca295  bl       #0x97a04d8
0000000002f1d3dc  0800180a  and      w8, w0, w24
0000000002f1d3e0  28010036  tbz      w8, #0, #0x2f1d404
0000000002f1d3e4  601241f9  ldr      x0, [x19, #0x220]
0000000002f1d3e8  800400b4  cbz      x0, #0x2f1d478
0000000002f1d3ec  21008052  mov      w1, #1
0000000002f1d3f0  40000094  bl       #0x2f1d4f0 ; Torappu.Battle.Abilities.AbilityEventCounter.NotCountTimes
0000000002f1d3f4  601241f9  ldr      x0, [x19, #0x220]
0000000002f1d3f8  000400b4  cbz      x0, #0x2f1d478
0000000002f1d3fc  21008052  mov      w1, #1
0000000002f1d400  6e000094  bl       #0x2f1d5b8 ; Torappu.Battle.Abilities.AbilityEventCounter.NotEmitSpareShotAudioNext
0000000002f1d404  88024039  ldrb     w8, [x20]
0000000002f1d408  1f010071  cmp      w8, #0
0000000002f1d40c  e0179f1a  cset     w0, eq
0000000002f1d410  13000014  b        #0x2f1d45c
0000000002f1d414  e8b804f0  adrp     x8, #0xc63c000
0000000002f1d418  088140f9  ldr      x8, [x8, #0x100]
0000000002f1d41c  29008052  mov      w9, #1
0000000002f1d420  c9020039  strb     w9, [x22]
0000000002f1d424  743642b9  ldr      w20, [x19, #0x234]
0000000002f1d428  000140f9  ldr      x0, [x8]
0000000002f1d42c  b53240b9  ldr      w21, [x21, #0x30]
0000000002f1d430  08e040b9  ldr      w8, [x0, #0xe0]
0000000002f1d434  48000035  cbnz     w8, #0x2f1d43c
0000000002f1d438  8a83d197  bl       #0x237e260
0000000002f1d43c  e803352a  mvn      w8, w21
0000000002f1d440  8102080b  add      w1, w20, w8
0000000002f1d444  e0031f2a  mov      w0, wzr
0000000002f1d448  e2031faa  mov      x2, xzr
0000000002f1d44c  70c49795  bl       #0x950e60c ; Torappu.MathUtil.Max
0000000002f1d450  e803002a  mov      w8, w0
0000000002f1d454  e0031f2a  mov      w0, wzr
0000000002f1d458  683602b9  str      w8, [x19, #0x234]
0000000002f1d45c  f37b45a9  ldp      x19, x30, [sp, #0x50]
0000000002f1d460  f55344a9  ldp      x21, x20, [sp, #0x40]
0000000002f1d464  f75b43a9  ldp      x23, x22, [sp, #0x30]
0000000002f1d468  f96342a9  ldp      x25, x24, [sp, #0x20]
0000000002f1d46c  fb6b41a9  ldp      x27, x26, [sp, #0x10]
0000000002f1d470  fc0746f8  ldr      x28, [sp], #0x60
0000000002f1d474  c0035fd6  ret      
0000000002f1d478  8383d197  bl       #0x237e284
