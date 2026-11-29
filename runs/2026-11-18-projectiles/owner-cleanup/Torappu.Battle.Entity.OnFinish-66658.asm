; candidate: Torappu.Battle.Entity.OnFinish
; image=Assembly-CSharp.dll metadata_id=66658 token=0x6010463
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
000000000267ad50  fa0f1bf8  str      x26, [sp, #-0x50]!
000000000267ad54  f96301a9  stp      x25, x24, [sp, #0x10]
000000000267ad58  f75b02a9  stp      x23, x22, [sp, #0x20]
000000000267ad5c  f55303a9  stp      x21, x20, [sp, #0x30]
000000000267ad60  f37b04a9  stp      x19, x30, [sp, #0x40]
000000000267ad64  964005f0  adrp     x22, #0xce8d000
000000000267ad68  95fd04f0  adrp     x21, #0xc62d000
000000000267ad6c  c8365d39  ldrb     w8, [x22, #0x74d]
000000000267ad70  b52245f9  ldr      x21, [x21, #0xa40]
000000000267ad74  f403012a  mov      w20, w1
000000000267ad78  f30300aa  mov      x19, x0
000000000267ad7c  48020037  tbnz     w8, #0, #0x267adc4
000000000267ad80  400605d0  adrp     x0, #0xc744000
000000000267ad84  00dc46f9  ldr      x0, [x0, #0xdb8]
000000000267ad88  f60cf497  bl       #0x237e160
000000000267ad8c  e00305f0  adrp     x0, #0xc6f9000
000000000267ad90  008444f9  ldr      x0, [x0, #0x908]
000000000267ad94  f30cf497  bl       #0x237e160
000000000267ad98  80fd04f0  adrp     x0, #0xc62d000
000000000267ad9c  002045f9  ldr      x0, [x0, #0xa40]
000000000267ada0  f00cf497  bl       #0x237e160
000000000267ada4  20010590  adrp     x0, #0xc69e000
000000000267ada8  00b042f9  ldr      x0, [x0, #0x560]
000000000267adac  ed0cf497  bl       #0x237e160
000000000267adb0  800105d0  adrp     x0, #0xc6ac000
000000000267adb4  00a843f9  ldr      x0, [x0, #0x750]
000000000267adb8  ea0cf497  bl       #0x237e160
000000000267adbc  28008052  mov      w8, #1
000000000267adc0  c8361d39  strb     w8, [x22, #0x74d]
000000000267adc4  a00240f9  ldr      x0, [x21]
000000000267adc8  08e040b9  ldr      w8, [x0, #0xe0]
000000000267adcc  68000035  cbnz     w8, #0x267add8
000000000267add0  240df497  bl       #0x237e260
000000000267add4  a00240f9  ldr      x0, [x21]
000000000267add8  085c40f9  ldr      x8, [x0, #0xb8]
000000000267addc  008544f9  ldr      x0, [x8, #0x908]
000000000267ade0  400100b4  cbz      x0, #0x267ae08
000000000267ade4  e10313aa  mov      x1, x19
000000000267ade8  e203142a  mov      w2, w20
000000000267adec  f37b44a9  ldp      x19, x30, [sp, #0x40]
000000000267adf0  f55343a9  ldp      x21, x20, [sp, #0x30]
000000000267adf4  f75b42a9  ldp      x23, x22, [sp, #0x20]
000000000267adf8  f96341a9  ldp      x25, x24, [sp, #0x10]
000000000267adfc  e3031faa  mov      x3, xzr
000000000267ae00  fa0745f8  ldr      x26, [sp], #0x50
000000000267ae04  3cd4a514  b        #0x4fefef4 ; XLua.DelegateBridge.__Gen_Delegate_Imp3026
000000000267ae08  e00313aa  mov      x0, x19
000000000267ae0c  b2bcff97  bl       #0x266a0d4 ; Torappu.Battle.Entity.get_context
000000000267ae10  801100b4  cbz      x0, #0x267b040
000000000267ae14  000840f9  ldr      x0, [x0, #0x10]
000000000267ae18  401100b4  cbz      x0, #0x267b040
000000000267ae1c  e80305f0  adrp     x8, #0xc6f9000
000000000267ae20  088544f9  ldr      x8, [x8, #0x908]
000000000267ae24  010140f9  ldr      x1, [x8]
000000000267ae28  26957595  bl       #0x83e02c0
000000000267ae2c  a80240f9  ldr      x8, [x21]
000000000267ae30  f50300aa  mov      x21, x0
000000000267ae34  09e140b9  ldr      w9, [x8, #0xe0]
000000000267ae38  69000035  cbnz     w9, #0x267ae44
000000000267ae3c  e00308aa  mov      x0, x8
000000000267ae40  080df497  bl       #0x237e260
000000000267ae44  e003142a  mov      w0, w20
000000000267ae48  7f000094  bl       #0x267b044 ; Torappu.Battle.Entity.IfReasonIsDeath
000000000267ae4c  f8ff04b0  adrp     x24, #0xc677000
000000000267ae50  186b43f9  ldr      x24, [x24, #0x6d0]
000000000267ae54  200a0036  tbz      w0, #0, #0x267af98
000000000267ae58  9a0105d0  adrp     x26, #0xc6ac000
000000000267ae5c  5aab43f9  ldr      x26, [x26, #0x750]
000000000267ae60  400340f9  ldr      x0, [x26]
000000000267ae64  6a676295  bl       #0x7f14c0c
000000000267ae68  c00e00b4  cbz      x0, #0x267b040
000000000267ae6c  39010590  adrp     x25, #0xc69e000
000000000267ae70  39b342f9  ldr      x25, [x25, #0x560]
000000000267ae74  e1031faa  mov      x1, xzr
000000000267ae78  416bfc97  bl       #0x2595b7c ; Torappu.Battle.BattleController.get_logger
000000000267ae7c  e00600b4  cbz      x0, #0x267af58
000000000267ae80  f50100b4  cbz      x21, #0x267aebc
000000000267ae84  480605d0  adrp     x8, #0xc744000
000000000267ae88  08dd46f9  ldr      x8, [x8, #0xdb8]
000000000267ae8c  09034039  ldrb     w9, [x24]
000000000267ae90  a00240f9  ldr      x0, [x21]
000000000267ae94  010140f9  ldr      x1, [x8]
000000000267ae98  a9000034  cbz      w9, #0x267aeac
000000000267ae9c  533bf597  bl       #0x23c9be8
000000000267aea0  1f000072  tst      w0, #1
000000000267aea4  b6129f9a  csel     x22, x21, xzr, ne
000000000267aea8  06000014  b        #0x267aec0
000000000267aeac  09c04439  ldrb     w9, [x0, #0x130]
000000000267aeb0  28c04439  ldrb     w8, [x1, #0x130]
000000000267aeb4  3f01086b  cmp      w9, w8
000000000267aeb8  820b0054  b.hs     #0x267b028
000000000267aebc  f6031faa  mov      x22, xzr
000000000267aec0  200340f9  ldr      x0, [x25]
000000000267aec4  08e040b9  ldr      w8, [x0, #0xe0]
000000000267aec8  48000035  cbnz     w8, #0x267aed0
000000000267aecc  e50cf497  bl       #0x237e260
000000000267aed0  e00316aa  mov      x0, x22
000000000267aed4  e1031faa  mov      x1, xzr
000000000267aed8  e2031faa  mov      x2, xzr
000000000267aedc  7f95c495  bl       #0x97a04d8
000000000267aee0  e0010036  tbz      w0, #0, #0x267af1c
000000000267aee4  400340f9  ldr      x0, [x26]
000000000267aee8  49676295  bl       #0x7f14c0c
000000000267aeec  a00a00b4  cbz      x0, #0x267b040
000000000267aef0  e1031faa  mov      x1, xzr
000000000267aef4  226bfc97  bl       #0x2595b7c ; Torappu.Battle.BattleController.get_logger
000000000267aef8  560a00b4  cbz      x22, #0x267b040
000000000267aefc  f70300aa  mov      x23, x0
000000000267af00  e00316aa  mov      x0, x22
000000000267af04  32b9ff97  bl       #0x26693cc ; Torappu.Battle.Entity.get_id
000000000267af08  d70900b4  cbz      x23, #0x267b040
000000000267af0c  e10300aa  mov      x1, x0
000000000267af10  e00317aa  mov      x0, x23
000000000267af14  e2031faa  mov      x2, xzr
000000000267af18  da4f0094  bl       #0x268ee80 ; Torappu.Battle.BattleLogger.LogExtraBattleInfoCharacterKillCount
000000000267af1c  9f0e0071  cmp      w20, #3
000000000267af20  c1010054  b.ne     #0x267af58
000000000267af24  400340f9  ldr      x0, [x26]
000000000267af28  39676295  bl       #0x7f14c0c
000000000267af2c  a00800b4  cbz      x0, #0x267b040
000000000267af30  e1031faa  mov      x1, xzr
000000000267af34  126bfc97  bl       #0x2595b7c ; Torappu.Battle.BattleController.get_logger
000000000267af38  f60300aa  mov      x22, x0
000000000267af3c  e00313aa  mov      x0, x19
000000000267af40  23b9ff97  bl       #0x26693cc ; Torappu.Battle.Entity.get_id
000000000267af44  f60700b4  cbz      x22, #0x267b040
000000000267af48  e10300aa  mov      x1, x0
000000000267af4c  e00316aa  mov      x0, x22
000000000267af50  e2031faa  mov      x2, xzr
000000000267af54  fe4f0094  bl       #0x268ef4c ; Torappu.Battle.BattleLogger.LogExtraBattleInfoEnemyDieBecauseOfFallDown
000000000267af58  200340f9  ldr      x0, [x25]
000000000267af5c  08e040b9  ldr      w8, [x0, #0xe0]
000000000267af60  48000035  cbnz     w8, #0x267af68
000000000267af64  bf0cf497  bl       #0x237e260
000000000267af68  e00315aa  mov      x0, x21
000000000267af6c  e1031faa  mov      x1, xzr
000000000267af70  e2031faa  mov      x2, xzr
000000000267af74  5995c495  bl       #0x97a04d8
000000000267af78  a0000036  tbz      w0, #0, #0x267af8c
000000000267af7c  350600b4  cbz      x21, #0x267b040
000000000267af80  e00315aa  mov      x0, x21
000000000267af84  e10313aa  mov      x1, x19
000000000267af88  57000094  bl       #0x267b0e4 ; Torappu.Battle.Entity.OnTargetKilled
000000000267af8c  21008052  mov      w1, #1
000000000267af90  e00313aa  mov      x0, x19
000000000267af94  b1feff97  bl       #0x267aa58 ; Torappu.Battle.Entity.EmitEvent
000000000267af98  e00313aa  mov      x0, x19
000000000267af9c  26c0ff97  bl       #0x266b034 ; Torappu.Battle.Entity.get_buffContainer
000000000267afa0  000500b4  cbz      x0, #0x267b040
000000000267afa4  e103142a  mov      w1, w20
000000000267afa8  e20315aa  mov      x2, x21
000000000267afac  e3031faa  mov      x3, xzr
000000000267afb0  91f0fd97  bl       #0x25f71f4 ; .BuffContainer.OnOwnerFinish
000000000267afb4  e00313aa  mov      x0, x19
000000000267afb8  1fc0ff97  bl       #0x266b034 ; Torappu.Battle.Entity.get_buffContainer
000000000267afbc  200400b4  cbz      x0, #0x267b040
000000000267afc0  21008052  mov      w1, #1
000000000267afc4  e2031faa  mov      x2, xzr
000000000267afc8  1ee5fd97  bl       #0x25f4440 ; .BuffContainer.Clear
000000000267afcc  08034039  ldrb     w8, [x24]
000000000267afd0  68000034  cbz      w8, #0x267afdc
000000000267afd4  600240f9  ldr      x0, [x19]
000000000267afd8  023bf597  bl       #0x23c9be0
000000000267afdc  680240f9  ldr      x8, [x19]
000000000267afe0  e00313aa  mov      x0, x19
000000000267afe4  095144f9  ldr      x9, [x8, #0x8a0]
000000000267afe8  015544f9  ldr      x1, [x8, #0x8a8]
000000000267afec  20013fd6  blr      x9
000000000267aff0  e00313aa  mov      x0, x19
000000000267aff4  f5faff97  bl       #0x2679bc8 ; Torappu.Battle.Entity.ClearHoldEffects
000000000267aff8  608240f9  ldr      x0, [x19, #0x100]
000000000267affc  200200b4  cbz      x0, #0x267b040
000000000267b000  e1031faa  mov      x1, xzr
000000000267b004  341d0094  bl       #0x26824d4 ; .EPController.OnFinish
000000000267b008  e00313aa  mov      x0, x19
000000000267b00c  f37b44a9  ldp      x19, x30, [sp, #0x40]
000000000267b010  f55343a9  ldp      x21, x20, [sp, #0x30]
000000000267b014  f75b42a9  ldp      x23, x22, [sp, #0x20]
000000000267b018  f96341a9  ldp      x25, x24, [sp, #0x10]
000000000267b01c  41008052  mov      w1, #2
000000000267b020  fa0745f8  ldr      x26, [sp], #0x50
000000000267b024  8dfeff17  b        #0x267aa58 ; Torappu.Battle.Entity.EmitEvent
000000000267b028  096440f9  ldr      x9, [x0, #0xc8]
000000000267b02c  280d088b  add      x8, x9, x8, lsl #3
000000000267b030  08815ff8  ldur     x8, [x8, #-8]
000000000267b034  1f0101eb  cmp      x8, x1
000000000267b038  b6029f9a  csel     x22, x21, xzr, eq
000000000267b03c  a1ffff17  b        #0x267aec0
000000000267b040  910cf497  bl       #0x237e284
