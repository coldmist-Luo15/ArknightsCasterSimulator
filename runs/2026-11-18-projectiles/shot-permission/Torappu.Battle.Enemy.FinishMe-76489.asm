; candidate: Torappu.Battle.Enemy.FinishMe
; image=Assembly-CSharp.dll metadata_id=76489 token=0x6012aca
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002a0e7b0  ffc303d1  sub      sp, sp, #0xf0
0000000002a0e7b4  fc6f09a9  stp      x28, x27, [sp, #0x90]
0000000002a0e7b8  fa670aa9  stp      x26, x25, [sp, #0xa0]
0000000002a0e7bc  f85f0ba9  stp      x24, x23, [sp, #0xb0]
0000000002a0e7c0  f6570ca9  stp      x22, x21, [sp, #0xc0]
0000000002a0e7c4  f44f0da9  stp      x20, x19, [sp, #0xd0]
0000000002a0e7c8  fd7b0ea9  stp      x29, x30, [sp, #0xe0]
0000000002a0e7cc  162405b0  adrp     x22, #0xce8f000
0000000002a0e7d0  75e804d0  adrp     x21, #0xc71c000
0000000002a0e7d4  c8365c39  ldrb     w8, [x22, #0x70d]
0000000002a0e7d8  b54646f9  ldr      x21, [x21, #0xc88]
0000000002a0e7dc  f303012a  mov      w19, w1
0000000002a0e7e0  f40300aa  mov      x20, x0
0000000002a0e7e4  28070037  tbnz     w8, #0, #0x2a0e8c8
0000000002a0e7e8  a0e904d0  adrp     x0, #0xc744000
0000000002a0e7ec  00dc46f9  ldr      x0, [x0, #0xdb8]
0000000002a0e7f0  5cbee597  bl       #0x237e160
0000000002a0e7f4  80de04f0  adrp     x0, #0xc5e1000
0000000002a0e7f8  005c47f9  ldr      x0, [x0, #0xeb8]
0000000002a0e7fc  59bee597  bl       #0x237e160
0000000002a0e800  40e704b0  adrp     x0, #0xc6f7000
0000000002a0e804  009c40f9  ldr      x0, [x0, #0x138]
0000000002a0e808  56bee597  bl       #0x237e160
0000000002a0e80c  40e704f0  adrp     x0, #0xc6f9000
0000000002a0e810  008444f9  ldr      x0, [x0, #0x908]
0000000002a0e814  53bee597  bl       #0x237e160
0000000002a0e818  40de04b0  adrp     x0, #0xc5d7000
0000000002a0e81c  00c442f9  ldr      x0, [x0, #0x588]
0000000002a0e820  50bee597  bl       #0x237e160
0000000002a0e824  60e804d0  adrp     x0, #0xc71c000
0000000002a0e828  004446f9  ldr      x0, [x0, #0xc88]
0000000002a0e82c  4dbee597  bl       #0x237e160
0000000002a0e830  e0e004f0  adrp     x0, #0xc62d000
0000000002a0e834  002045f9  ldr      x0, [x0, #0xa40]
0000000002a0e838  4abee597  bl       #0x237e160
0000000002a0e83c  20e104f0  adrp     x0, #0xc635000
0000000002a0e840  001443f9  ldr      x0, [x0, #0x628]
0000000002a0e844  47bee597  bl       #0x237e160
0000000002a0e848  20de04b0  adrp     x0, #0xc5d3000
0000000002a0e84c  001841f9  ldr      x0, [x0, #0x230]
0000000002a0e850  44bee597  bl       #0x237e160
0000000002a0e854  00e704f0  adrp     x0, #0xc6f1000
0000000002a0e858  00a846f9  ldr      x0, [x0, #0xd50]
0000000002a0e85c  41bee597  bl       #0x237e160
0000000002a0e860  60e604b0  adrp     x0, #0xc6db000
0000000002a0e864  00f847f9  ldr      x0, [x0, #0xff0]
0000000002a0e868  3ebee597  bl       #0x237e160
0000000002a0e86c  60e204d0  adrp     x0, #0xc65c000
0000000002a0e870  008842f9  ldr      x0, [x0, #0x510]
0000000002a0e874  3bbee597  bl       #0x237e160
0000000002a0e878  40e404d0  adrp     x0, #0xc698000
0000000002a0e87c  004046f9  ldr      x0, [x0, #0xc80]
0000000002a0e880  38bee597  bl       #0x237e160
0000000002a0e884  e0de04f0  adrp     x0, #0xc5ed000
0000000002a0e888  002c45f9  ldr      x0, [x0, #0xa58]
0000000002a0e88c  35bee597  bl       #0x237e160
0000000002a0e890  80e40490  adrp     x0, #0xc69e000
0000000002a0e894  00b042f9  ldr      x0, [x0, #0x560]
0000000002a0e898  32bee597  bl       #0x237e160
0000000002a0e89c  40e30490  adrp     x0, #0xc676000
0000000002a0e8a0  004445f9  ldr      x0, [x0, #0xa88]
0000000002a0e8a4  2fbee597  bl       #0x237e160
0000000002a0e8a8  e0e404d0  adrp     x0, #0xc6ac000
0000000002a0e8ac  00a843f9  ldr      x0, [x0, #0x750]
0000000002a0e8b0  2cbee597  bl       #0x237e160
0000000002a0e8b4  60e10490  adrp     x0, #0xc63a000
0000000002a0e8b8  000846f9  ldr      x0, [x0, #0xc10]
0000000002a0e8bc  29bee597  bl       #0x237e160
0000000002a0e8c0  28008052  mov      w8, #1
0000000002a0e8c4  c8361c39  strb     w8, [x22, #0x70d]
0000000002a0e8c8  a00240f9  ldr      x0, [x21]
0000000002a0e8cc  08e040b9  ldr      w8, [x0, #0xe0]
0000000002a0e8d0  68000035  cbnz     w8, #0x2a0e8dc
0000000002a0e8d4  63bee597  bl       #0x237e260
0000000002a0e8d8  a00240f9  ldr      x0, [x21]
0000000002a0e8dc  085c40f9  ldr      x8, [x0, #0xb8]
0000000002a0e8e0  005543f9  ldr      x0, [x8, #0x6a8]
0000000002a0e8e4  800100b4  cbz      x0, #0x2a0e914
0000000002a0e8e8  e10314aa  mov      x1, x20
0000000002a0e8ec  e203132a  mov      w2, w19
0000000002a0e8f0  fd7b4ea9  ldp      x29, x30, [sp, #0xe0]
0000000002a0e8f4  f44f4da9  ldp      x20, x19, [sp, #0xd0]
0000000002a0e8f8  f6574ca9  ldp      x22, x21, [sp, #0xc0]
0000000002a0e8fc  f85f4ba9  ldp      x24, x23, [sp, #0xb0]
0000000002a0e900  fa674aa9  ldp      x26, x25, [sp, #0xa0]
0000000002a0e904  fc6f49a9  ldp      x28, x27, [sp, #0x90]
0000000002a0e908  e3031faa  mov      x3, xzr
0000000002a0e90c  ffc30391  add      sp, sp, #0xf0
0000000002a0e910  79859714  b        #0x4fefef4 ; XLua.DelegateBridge.__Gen_Delegate_Imp3026
0000000002a0e914  7f220071  cmp      w19, #8
0000000002a0e918  60000054  b.eq     #0x2a0e924
0000000002a0e91c  7f0a0071  cmp      w19, #2
0000000002a0e920  21010054  b.ne     #0x2a0e944
0000000002a0e924  e00314aa  mov      x0, x20
0000000002a0e928  bccaff97  bl       #0x2a01418 ; Torappu.Battle.Enemy.get_stateMachine
0000000002a0e92c  402a00b4  cbz      x0, #0x2a0ee74
0000000002a0e930  68e604b0  adrp     x8, #0xc6db000
0000000002a0e934  08f947f9  ldr      x8, [x8, #0xff0]
0000000002a0e938  a1008052  mov      w1, #5
0000000002a0e93c  020140f9  ldr      x2, [x8]
0000000002a0e940  895a0495  bl       #0x6b25364
0000000002a0e944  f7e404d0  adrp     x23, #0xc6ac000
0000000002a0e948  f7aa43f9  ldr      x23, [x23, #0x750]
0000000002a0e94c  e00314aa  mov      x0, x20
0000000002a0e950  f0eeff97  bl       #0x2a0a510 ; Torappu.Battle.Enemy.LogRuntimeSnapshotIfNot
0000000002a0e954  e8830191  add      x8, sp, #0x60
0000000002a0e958  e00314aa  mov      x0, x20
0000000002a0e95c  7fc4ff97  bl       #0x29ffb58 ; Torappu.Battle.Enemy.get_options
0000000002a0e960  e8234239  ldrb     w8, [sp, #0x88]
0000000002a0e964  08030037  tbnz     w8, #0, #0x2a0e9c4
0000000002a0e968  e00240f9  ldr      x0, [x23]
0000000002a0e96c  a8185495  bl       #0x7f14c0c
0000000002a0e970  202800b4  cbz      x0, #0x2a0ee74
0000000002a0e974  e1031faa  mov      x1, xzr
0000000002a0e978  811cee97  bl       #0x2595b7c ; Torappu.Battle.BattleController.get_logger
0000000002a0e97c  f50300aa  mov      x21, x0
0000000002a0e980  e00314aa  mov      x0, x20
0000000002a0e984  fec1ff97  bl       #0x29ff17c ; Torappu.Battle.Enemy.get_data
0000000002a0e988  f60300aa  mov      x22, x0
0000000002a0e98c  e8830191  add      x8, sp, #0x60
0000000002a0e990  e00314aa  mov      x0, x20
0000000002a0e994  71c4ff97  bl       #0x29ffb58 ; Torappu.Battle.Enemy.get_options
0000000002a0e998  f52600b4  cbz      x21, #0x2a0ee74
0000000002a0e99c  e10343ad  ldp      q1, q0, [sp, #0x60]
0000000002a0e9a0  e223c03d  ldr      q2, [sp, #0x80]
0000000002a0e9a4  e2c30091  add      x2, sp, #0x30
0000000002a0e9a8  e00315aa  mov      x0, x21
0000000002a0e9ac  e10316aa  mov      x1, x22
0000000002a0e9b0  e303132a  mov      w3, w19
0000000002a0e9b4  e4031faa  mov      x4, xzr
0000000002a0e9b8  e18301ad  stp      q1, q0, [sp, #0x30]
0000000002a0e9bc  e217803d  str      q2, [sp, #0x50]
0000000002a0e9c0  2405f297  bl       #0x268fe50 ; Torappu.Battle.BattleLogger.OnEnemyFinish
0000000002a0e9c4  e8e004f0  adrp     x8, #0xc62d000
0000000002a0e9c8  082145f9  ldr      x8, [x8, #0xa40]
0000000002a0e9cc  000140f9  ldr      x0, [x8]
0000000002a0e9d0  08e040b9  ldr      w8, [x0, #0xe0]
0000000002a0e9d4  48000035  cbnz     w8, #0x2a0e9dc
0000000002a0e9d8  22bee597  bl       #0x237e260
0000000002a0e9dc  e003132a  mov      w0, w19
0000000002a0e9e0  e1031faa  mov      x1, xzr
0000000002a0e9e4  98b1f197  bl       #0x267b044 ; Torappu.Battle.Entity.IfReasonIsDeath
0000000002a0e9e8  40210036  tbz      w0, #0, #0x2a0ee10
0000000002a0e9ec  e00314aa  mov      x0, x20
0000000002a0e9f0  e1031faa  mov      x1, xzr
0000000002a0e9f4  b86df197  bl       #0x266a0d4 ; Torappu.Battle.Entity.get_context
0000000002a0e9f8  e02300b4  cbz      x0, #0x2a0ee74
0000000002a0e9fc  000840f9  ldr      x0, [x0, #0x10]
0000000002a0ea00  a02300b4  cbz      x0, #0x2a0ee74
0000000002a0ea04  48e704f0  adrp     x8, #0xc6f9000
0000000002a0ea08  088544f9  ldr      x8, [x8, #0x908]
0000000002a0ea0c  010140f9  ldr      x1, [x8]
0000000002a0ea10  2c466795  bl       #0x83e02c0
0000000002a0ea14  400200b4  cbz      x0, #0x2a0ea5c
0000000002a0ea18  a8e904d0  adrp     x8, #0xc744000
0000000002a0ea1c  49e304b0  adrp     x9, #0xc677000
0000000002a0ea20  08dd46f9  ldr      x8, [x8, #0xdb8]
0000000002a0ea24  296943f9  ldr      x9, [x9, #0x6d0]
0000000002a0ea28  f50300aa  mov      x21, x0
0000000002a0ea2c  000040f9  ldr      x0, [x0]
0000000002a0ea30  010140f9  ldr      x1, [x8]
0000000002a0ea34  28014039  ldrb     w8, [x9]
0000000002a0ea38  a8000034  cbz      w8, #0x2a0ea4c
0000000002a0ea3c  6bece697  bl       #0x23c9be8
0000000002a0ea40  1f000072  tst      w0, #1
0000000002a0ea44  b8129f9a  csel     x24, x21, xzr, ne
0000000002a0ea48  06000014  b        #0x2a0ea60
0000000002a0ea4c  09c04439  ldrb     w9, [x0, #0x130]
0000000002a0ea50  28c04439  ldrb     w8, [x1, #0x130]
0000000002a0ea54  3f01086b  cmp      w9, w8
0000000002a0ea58  22200054  b.hs     #0x2a0ee5c
0000000002a0ea5c  f8031faa  mov      x24, xzr
0000000002a0ea60  e00314aa  mov      x0, x20
0000000002a0ea64  e1031faa  mov      x1, xzr
0000000002a0ea68  9b6df197  bl       #0x266a0d4 ; Torappu.Battle.Entity.get_context
0000000002a0ea6c  402000b4  cbz      x0, #0x2a0ee74
0000000002a0ea70  001c40f9  ldr      x0, [x0, #0x38]
0000000002a0ea74  002000b4  cbz      x0, #0x2a0ee74
0000000002a0ea78  48e704b0  adrp     x8, #0xc6f7000
0000000002a0ea7c  089d40f9  ldr      x8, [x8, #0x138]
0000000002a0ea80  010140f9  ldr      x1, [x8]
0000000002a0ea84  0f466795  bl       #0x83e02c0
0000000002a0ea88  fb0300aa  mov      x27, x0
0000000002a0ea8c  e00314aa  mov      x0, x20
0000000002a0ea90  e1031faa  mov      x1, xzr
0000000002a0ea94  906df197  bl       #0x266a0d4 ; Torappu.Battle.Entity.get_context
0000000002a0ea98  e01e00b4  cbz      x0, #0x2a0ee74
0000000002a0ea9c  001440f9  ldr      x0, [x0, #0x28]
0000000002a0eaa0  a01e00b4  cbz      x0, #0x2a0ee74
0000000002a0eaa4  48de04b0  adrp     x8, #0xc5d7000
0000000002a0eaa8  08c542f9  ldr      x8, [x8, #0x588]
0000000002a0eaac  55e30490  adrp     x21, #0xc676000
0000000002a0eab0  97e40490  adrp     x23, #0xc69e000
0000000002a0eab4  010140f9  ldr      x1, [x8]
0000000002a0eab8  b54645f9  ldr      x21, [x21, #0xa88]
0000000002a0eabc  f7b242f9  ldr      x23, [x23, #0x560]
0000000002a0eac0  f7466795  bl       #0x83e069c
0000000002a0eac4  a80240f9  ldr      x8, [x21]
0000000002a0eac8  f90300aa  mov      x25, x0
0000000002a0eacc  e00308aa  mov      x0, x8
0000000002a0ead0  6a135495  bl       #0x7f13878
0000000002a0ead4  e80240f9  ldr      x8, [x23]
0000000002a0ead8  9a6a42f9  ldr      x26, [x20, #0x4d0]
0000000002a0eadc  f60300aa  mov      x22, x0
0000000002a0eae0  09e140b9  ldr      w9, [x8, #0xe0]
0000000002a0eae4  69000035  cbnz     w9, #0x2a0eaf0
0000000002a0eae8  e00308aa  mov      x0, x8
0000000002a0eaec  ddbde597  bl       #0x237e260
0000000002a0eaf0  75e10490  adrp     x21, #0xc63a000
0000000002a0eaf4  b50a46f9  ldr      x21, [x21, #0xc10]
0000000002a0eaf8  e00318aa  mov      x0, x24
0000000002a0eafc  e1031faa  mov      x1, xzr
0000000002a0eb00  e2031faa  mov      x2, xzr
0000000002a0eb04  7546b695  bl       #0x97a04d8
0000000002a0eb08  e0000036  tbz      w0, #0, #0x2a0eb24
0000000002a0eb0c  581b00b4  cbz      x24, #0x2a0ee74
0000000002a0eb10  e00318aa  mov      x0, x24
0000000002a0eb14  e1031faa  mov      x1, xzr
0000000002a0eb18  b36af197  bl       #0x26695e4 ; Torappu.Battle.Entity.get_realId
0000000002a0eb1c  fc0300aa  mov      x28, x0
0000000002a0eb20  04000014  b        #0x2a0eb30
0000000002a0eb24  a80240f9  ldr      x8, [x21]
0000000002a0eb28  085d40f9  ldr      x8, [x8, #0xb8]
0000000002a0eb2c  1c0140f9  ldr      x28, [x8]
0000000002a0eb30  e00240f9  ldr      x0, [x23]
0000000002a0eb34  08e040b9  ldr      w8, [x0, #0xe0]
0000000002a0eb38  48000035  cbnz     w8, #0x2a0eb40
0000000002a0eb3c  c9bde597  bl       #0x237e260
0000000002a0eb40  e00318aa  mov      x0, x24
0000000002a0eb44  e1031faa  mov      x1, xzr
0000000002a0eb48  e2031faa  mov      x2, xzr
0000000002a0eb4c  6346b695  bl       #0x97a04d8
0000000002a0eb50  fc6b02a9  stp      x28, x26, [sp, #0x20]
0000000002a0eb54  40020036  tbz      w0, #0, #0x2a0eb9c
0000000002a0eb58  f81800b4  cbz      x24, #0x2a0ee74
0000000002a0eb5c  e00318aa  mov      x0, x24
0000000002a0eb60  e1031faa  mov      x1, xzr
0000000002a0eb64  85e60094  bl       #0x2a48578 ; Torappu.Battle.Unit.get_currentModeIndex
0000000002a0eb68  08e704f0  adrp     x8, #0xc6f1000
0000000002a0eb6c  08a946f9  ldr      x8, [x8, #0xd50]
0000000002a0eb70  f503002a  mov      w21, w0
0000000002a0eb74  080140f9  ldr      x8, [x8]
0000000002a0eb78  09e140b9  ldr      w9, [x8, #0xe0]
0000000002a0eb7c  69000035  cbnz     w9, #0x2a0eb88
0000000002a0eb80  e00308aa  mov      x0, x8
0000000002a0eb84  b7bde597  bl       #0x237e260
0000000002a0eb88  e003152a  mov      w0, w21
0000000002a0eb8c  e1031faa  mov      x1, xzr
0000000002a0eb90  bd5aac95  bl       #0x9525684 ; Torappu.HGString.Int2Str
0000000002a0eb94  f80300aa  mov      x24, x0
0000000002a0eb98  04000014  b        #0x2a0eba8
0000000002a0eb9c  a80240f9  ldr      x8, [x21]
0000000002a0eba0  085d40f9  ldr      x8, [x8, #0xb8]
0000000002a0eba4  180140f9  ldr      x24, [x8]
0000000002a0eba8  9cde04f0  adrp     x28, #0xc5e1000
0000000002a0ebac  f5de04f0  adrp     x21, #0xc5ed000
0000000002a0ebb0  9c5f47f9  ldr      x28, [x28, #0xeb8]
0000000002a0ebb4  b52e45f9  ldr      x21, [x21, #0xa58]
0000000002a0ebb8  e00314aa  mov      x0, x20
0000000002a0ebbc  e1031faa  mov      x1, xzr
0000000002a0ebc0  036af197  bl       #0x26693cc ; Torappu.Battle.Entity.get_id
0000000002a0ebc4  fa0300aa  mov      x26, x0
0000000002a0ebc8  e00314aa  mov      x0, x20
0000000002a0ebcc  a9c9ff97  bl       #0x2a01270 ; Torappu.Battle.Enemy.get_enemyTags
0000000002a0ebd0  810340f9  ldr      x1, [x28]
0000000002a0ebd4  f96ae694  bl       #0x63a97b8
0000000002a0ebd8  e0010034  cbz      w0, #0x2a0ec14
0000000002a0ebdc  e00314aa  mov      x0, x20
0000000002a0ebe0  a4c9ff97  bl       #0x2a01270 ; Torappu.Battle.Enemy.get_enemyTags
0000000002a0ebe4  a80240f9  ldr      x8, [x21]
0000000002a0ebe8  fd0300aa  mov      x29, x0
0000000002a0ebec  e00308aa  mov      x0, x8
0000000002a0ebf0  a1bde597  bl       #0x237e274
0000000002a0ebf4  001400b4  cbz      x0, #0x2a0ee74
0000000002a0ebf8  68e204d0  adrp     x8, #0xc65c000
0000000002a0ebfc  088942f9  ldr      x8, [x8, #0x510]
0000000002a0ec00  e1031daa  mov      x1, x29
0000000002a0ec04  fc0300aa  mov      x28, x0
0000000002a0ec08  020140f9  ldr      x2, [x8]
0000000002a0ec0c  0ea31e95  bl       #0x71b7844
0000000002a0ec10  09000014  b        #0x2a0ec34
0000000002a0ec14  a00240f9  ldr      x0, [x21]
0000000002a0ec18  97bde597  bl       #0x237e274
0000000002a0ec1c  c01200b4  cbz      x0, #0x2a0ee74
0000000002a0ec20  48e404d0  adrp     x8, #0xc698000
0000000002a0ec24  084146f9  ldr      x8, [x8, #0xc80]
0000000002a0ec28  fc0300aa  mov      x28, x0
0000000002a0ec2c  010140f9  ldr      x1, [x8]
0000000002a0ec30  bba21e95  bl       #0x71b771c
0000000002a0ec34  e00314aa  mov      x0, x20
0000000002a0ec38  51c1ff97  bl       #0x29ff17c ; Torappu.Battle.Enemy.get_data
0000000002a0ec3c  c01100b4  cbz      x0, #0x2a0ee74
0000000002a0ec40  08e704f0  adrp     x8, #0xc6f1000
0000000002a0ec44  08a946f9  ldr      x8, [x8, #0xd50]
0000000002a0ec48  35de04b0  adrp     x21, #0xc5d3000
0000000002a0ec4c  1d3040b9  ldr      w29, [x0, #0x30]
0000000002a0ec50  080140f9  ldr      x8, [x8]
0000000002a0ec54  09e140b9  ldr      w9, [x8, #0xe0]
0000000002a0ec58  b51a41f9  ldr      x21, [x21, #0x230]
0000000002a0ec5c  69000035  cbnz     w9, #0x2a0ec68
0000000002a0ec60  e00308aa  mov      x0, x8
0000000002a0ec64  7fbde597  bl       #0x237e260
0000000002a0ec68  a10240f9  ldr      x1, [x21]
0000000002a0ec6c  e0031d2a  mov      w0, w29
0000000002a0ec70  0838e994  bl       #0x645cc90
0000000002a0ec74  e80240f9  ldr      x8, [x23]
0000000002a0ec78  fd0300aa  mov      x29, x0
0000000002a0ec7c  09e140b9  ldr      w9, [x8, #0xe0]
0000000002a0ec80  69000035  cbnz     w9, #0x2a0ec8c
0000000002a0ec84  e00308aa  mov      x0, x8
0000000002a0ec88  76bde597  bl       #0x237e260
0000000002a0ec8c  e0031baa  mov      x0, x27
0000000002a0ec90  e1031faa  mov      x1, xzr
0000000002a0ec94  e2031faa  mov      x2, xzr
0000000002a0ec98  1046b695  bl       #0x97a04d8
0000000002a0ec9c  75e10490  adrp     x21, #0xc63a000
0000000002a0eca0  b50a46f9  ldr      x21, [x21, #0xc10]
0000000002a0eca4  e0000036  tbz      w0, #0, #0x2a0ecc0
0000000002a0eca8  7b0e00b4  cbz      x27, #0x2a0ee74
0000000002a0ecac  e0031baa  mov      x0, x27
0000000002a0ecb0  e1031faa  mov      x1, xzr
0000000002a0ecb4  de0ff997  bl       #0x2852c2c ; Torappu.Battle.Projectile.get_originalKey
0000000002a0ecb8  fb0300aa  mov      x27, x0
0000000002a0ecbc  04000014  b        #0x2a0eccc
0000000002a0ecc0  a80240f9  ldr      x8, [x21]
0000000002a0ecc4  085d40f9  ldr      x8, [x8, #0xb8]
0000000002a0ecc8  1b0140f9  ldr      x27, [x8]
0000000002a0eccc  e00240f9  ldr      x0, [x23]
0000000002a0ecd0  08e040b9  ldr      w8, [x0, #0xe0]
0000000002a0ecd4  48000035  cbnz     w8, #0x2a0ecdc
0000000002a0ecd8  62bde597  bl       #0x237e260
0000000002a0ecdc  e00319aa  mov      x0, x25
0000000002a0ece0  e1031faa  mov      x1, xzr
0000000002a0ece4  e2031faa  mov      x2, xzr
0000000002a0ece8  fc45b695  bl       #0x97a04d8
0000000002a0ecec  e0000036  tbz      w0, #0, #0x2a0ed08
0000000002a0ecf0  390c00b4  cbz      x25, #0x2a0ee74
0000000002a0ecf4  e00319aa  mov      x0, x25
0000000002a0ecf8  e1031faa  mov      x1, xzr
0000000002a0ecfc  ed02ed97  bl       #0x254f8b0 ; Torappu.Battle.Ability.get_extraDataId
0000000002a0ed00  f90300aa  mov      x25, x0
0000000002a0ed04  04000014  b        #0x2a0ed14
0000000002a0ed08  a80240f9  ldr      x8, [x21]
0000000002a0ed0c  085d40f9  ldr      x8, [x8, #0xb8]
0000000002a0ed10  190140f9  ldr      x25, [x8]
0000000002a0ed14  e00314aa  mov      x0, x20
0000000002a0ed18  19c1ff97  bl       #0x29ff17c ; Torappu.Battle.Enemy.get_data
0000000002a0ed1c  c00a00b4  cbz      x0, #0x2a0ee74
0000000002a0ed20  08e704f0  adrp     x8, #0xc6f1000
0000000002a0ed24  08a946f9  ldr      x8, [x8, #0xd50]
0000000002a0ed28  37e104f0  adrp     x23, #0xc635000
0000000002a0ed2c  156040b9  ldr      w21, [x0, #0x60]
0000000002a0ed30  080140f9  ldr      x8, [x8]
0000000002a0ed34  09e140b9  ldr      w9, [x8, #0xe0]
0000000002a0ed38  f71643f9  ldr      x23, [x23, #0x628]
0000000002a0ed3c  69000035  cbnz     w9, #0x2a0ed48
0000000002a0ed40  e00308aa  mov      x0, x8
0000000002a0ed44  47bde597  bl       #0x237e260
0000000002a0ed48  e10240f9  ldr      x1, [x23]
0000000002a0ed4c  e003152a  mov      w0, w21
0000000002a0ed50  d037e994  bl       #0x645cc90
0000000002a0ed54  e1031faa  mov      x1, xzr
0000000002a0ed58  20098695  bl       #0x8b911d8
0000000002a0ed5c  00010036  tbz      w0, #0, #0x2a0ed7c
0000000002a0ed60  68e10490  adrp     x8, #0xc63a000
0000000002a0ed64  080946f9  ldr      x8, [x8, #0xc10]
0000000002a0ed68  080140f9  ldr      x8, [x8]
0000000002a0ed6c  085d40f9  ldr      x8, [x8, #0xb8]
0000000002a0ed70  000140f9  ldr      x0, [x8]
0000000002a0ed74  360200b5  cbnz     x22, #0x2a0edb8
0000000002a0ed78  3f000014  b        #0x2a0ee74
0000000002a0ed7c  e00314aa  mov      x0, x20
0000000002a0ed80  ffc0ff97  bl       #0x29ff17c ; Torappu.Battle.Enemy.get_data
0000000002a0ed84  800700b4  cbz      x0, #0x2a0ee74
0000000002a0ed88  08e704f0  adrp     x8, #0xc6f1000
0000000002a0ed8c  08a946f9  ldr      x8, [x8, #0xd50]
0000000002a0ed90  156040b9  ldr      w21, [x0, #0x60]
0000000002a0ed94  080140f9  ldr      x8, [x8]
0000000002a0ed98  09e140b9  ldr      w9, [x8, #0xe0]
0000000002a0ed9c  69000035  cbnz     w9, #0x2a0eda8
0000000002a0eda0  e00308aa  mov      x0, x8
0000000002a0eda4  2fbde597  bl       #0x237e260
0000000002a0eda8  e10240f9  ldr      x1, [x23]
0000000002a0edac  e003152a  mov      w0, w21
0000000002a0edb0  b837e994  bl       #0x645cc90
0000000002a0edb4  160600b4  cbz      x22, #0x2a0ee74
0000000002a0edb8  e30742a9  ldp      x3, x1, [sp, #0x20]
0000000002a0edbc  e07f01a9  stp      x0, xzr, [sp, #0x10]
0000000002a0edc0  22008052  mov      w2, #1
0000000002a0edc4  e00316aa  mov      x0, x22
0000000002a0edc8  e40318aa  mov      x4, x24
0000000002a0edcc  e5031aaa  mov      x5, x26
0000000002a0edd0  e6031caa  mov      x6, x28
0000000002a0edd4  e7031daa  mov      x7, x29
0000000002a0edd8  fb6700a9  stp      x27, x25, [sp]
0000000002a0eddc  a8f00194  bl       #0x2a8b07c ; Torappu.Battle.ExtraBattleLogDB.FetchLoggerIds
0000000002a0ede0  f7e404d0  adrp     x23, #0xc6ac000
0000000002a0ede4  f7aa43f9  ldr      x23, [x23, #0x750]
0000000002a0ede8  e00240f9  ldr      x0, [x23]
0000000002a0edec  88175495  bl       #0x7f14c0c
0000000002a0edf0  200400b4  cbz      x0, #0x2a0ee74
0000000002a0edf4  e1031faa  mov      x1, xzr
0000000002a0edf8  611bee97  bl       #0x2595b7c ; Torappu.Battle.BattleController.get_logger
0000000002a0edfc  c00300b4  cbz      x0, #0x2a0ee74
0000000002a0ee00  826a42f9  ldr      x2, [x20, #0x4d0]
0000000002a0ee04  21008052  mov      w1, #1
0000000002a0ee08  e3031faa  mov      x3, xzr
0000000002a0ee0c  1902f297  bl       #0x268f670 ; Torappu.Battle.BattleLogger.LogExtraBattleInfoAddCount
0000000002a0ee10  e00314aa  mov      x0, x20
0000000002a0ee14  e103132a  mov      w1, w19
0000000002a0ee18  e2031faa  mov      x2, xzr
0000000002a0ee1c  3da8f197  bl       #0x2678f10 ; Torappu.Battle.Entity.FinishMe
0000000002a0ee20  e00240f9  ldr      x0, [x23]
0000000002a0ee24  7a175495  bl       #0x7f14c0c
0000000002a0ee28  600200b4  cbz      x0, #0x2a0ee74
0000000002a0ee2c  e10314aa  mov      x1, x20
0000000002a0ee30  e203132a  mov      w2, w19
0000000002a0ee34  e3031faa  mov      x3, xzr
0000000002a0ee38  d689ee97  bl       #0x25b1590 ; Torappu.Battle.BattleController.OnEnemyFinished
0000000002a0ee3c  fd7b4ea9  ldp      x29, x30, [sp, #0xe0]
0000000002a0ee40  f44f4da9  ldp      x20, x19, [sp, #0xd0]
0000000002a0ee44  f6574ca9  ldp      x22, x21, [sp, #0xc0]
0000000002a0ee48  f85f4ba9  ldp      x24, x23, [sp, #0xb0]
0000000002a0ee4c  fa674aa9  ldp      x26, x25, [sp, #0xa0]
0000000002a0ee50  fc6f49a9  ldp      x28, x27, [sp, #0x90]
0000000002a0ee54  ffc30391  add      sp, sp, #0xf0
0000000002a0ee58  c0035fd6  ret      
0000000002a0ee5c  096440f9  ldr      x9, [x0, #0xc8]
0000000002a0ee60  280d088b  add      x8, x9, x8, lsl #3
0000000002a0ee64  08815ff8  ldur     x8, [x8, #-8]
0000000002a0ee68  1f0101eb  cmp      x8, x1
0000000002a0ee6c  b8029f9a  csel     x24, x21, xzr, eq
0000000002a0ee70  fcfeff17  b        #0x2a0ea60
0000000002a0ee74  04bde597  bl       #0x237e284
