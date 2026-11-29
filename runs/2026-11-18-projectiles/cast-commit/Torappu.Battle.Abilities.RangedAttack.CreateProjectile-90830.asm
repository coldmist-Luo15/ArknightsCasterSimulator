; candidate: Torappu.Battle.Abilities.RangedAttack.CreateProjectile
; image=Assembly-CSharp.dll metadata_id=90830 token=0x60162cf
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
0000000002e52bd8  f80f1cf8  str      x24, [sp, #-0x40]!
0000000002e52bdc  f75b01a9  stp      x23, x22, [sp, #0x10]
0000000002e52be0  f55302a9  stp      x21, x20, [sp, #0x20]
0000000002e52be4  f37b03a9  stp      x19, x30, [sp, #0x30]
0000000002e52be8  16020590  adrp     x22, #0xce92000
0000000002e52bec  97c104f0  adrp     x23, #0xc685000
0000000002e52bf0  c8624939  ldrb     w8, [x22, #0x258]
0000000002e52bf4  f78641f9  ldr      x23, [x23, #0x308]
0000000002e52bf8  f40302aa  mov      x20, x2
0000000002e52bfc  f50301aa  mov      x21, x1
0000000002e52c00  f30300aa  mov      x19, x0
0000000002e52c04  88010037  tbnz     w8, #0, #0x2e52c34
0000000002e52c08  a0c204f0  adrp     x0, #0xc6a9000
0000000002e52c0c  004c40f9  ldr      x0, [x0, #0x98]
0000000002e52c10  54add497  bl       #0x237e160
0000000002e52c14  80c104f0  adrp     x0, #0xc685000
0000000002e52c18  008441f9  ldr      x0, [x0, #0x308]
0000000002e52c1c  51add497  bl       #0x237e160
0000000002e52c20  c0c204d0  adrp     x0, #0xc6ac000
0000000002e52c24  00a843f9  ldr      x0, [x0, #0x750]
0000000002e52c28  4eadd497  bl       #0x237e160
0000000002e52c2c  28008052  mov      w8, #1
0000000002e52c30  c8620939  strb     w8, [x22, #0x258]
0000000002e52c34  e80240f9  ldr      x8, [x23]
0000000002e52c38  085d40f9  ldr      x8, [x8, #0xb8]
0000000002e52c3c  006140f9  ldr      x0, [x8, #0xc0]
0000000002e52c40  400100b4  cbz      x0, #0x2e52c68
0000000002e52c44  e10313aa  mov      x1, x19
0000000002e52c48  e20315aa  mov      x2, x21
0000000002e52c4c  e30314aa  mov      x3, x20
0000000002e52c50  f37b43a9  ldp      x19, x30, [sp, #0x30]
0000000002e52c54  f55342a9  ldp      x21, x20, [sp, #0x20]
0000000002e52c58  f75b41a9  ldp      x23, x22, [sp, #0x10]
0000000002e52c5c  e4031faa  mov      x4, xzr
0000000002e52c60  f80744f8  ldr      x24, [sp], #0x40
0000000002e52c64  fd808914  b        #0x50b3058 ; XLua.DelegateBridge.__Gen_Delegate_Imp4409
0000000002e52c68  c8c204d0  adrp     x8, #0xc6ac000
0000000002e52c6c  08a943f9  ldr      x8, [x8, #0x750]
0000000002e52c70  000140f9  ldr      x0, [x8]
0000000002e52c74  e6074395  bl       #0x7f14c0c
0000000002e52c78  28c104b0  adrp     x8, #0xc677000
0000000002e52c7c  086943f9  ldr      x8, [x8, #0x6d0]
0000000002e52c80  f60300aa  mov      x22, x0
0000000002e52c84  08014039  ldrb     w8, [x8]
0000000002e52c88  68000034  cbz      w8, #0x2e52c94
0000000002e52c8c  600240f9  ldr      x0, [x19]
0000000002e52c90  d4dbd597  bl       #0x23c9be0
0000000002e52c94  680240f9  ldr      x8, [x19]
0000000002e52c98  e00313aa  mov      x0, x19
0000000002e52c9c  095144f9  ldr      x9, [x8, #0x8a0]
0000000002e52ca0  015544f9  ldr      x1, [x8, #0x8a8]
0000000002e52ca4  20013fd6  blr      x9
0000000002e52ca8  f70300aa  mov      x23, x0
0000000002e52cac  e00313aa  mov      x0, x19
0000000002e52cb0  e1031faa  mov      x1, xzr
0000000002e52cb4  a2f1db97  bl       #0x254f33c ; Torappu.Battle.Ability.get_owner
0000000002e52cb8  f80300aa  mov      x24, x0
0000000002e52cbc  e00313aa  mov      x0, x19
0000000002e52cc0  93110094  bl       #0x2e5730c ; Torappu.Battle.Abilities.RangedAttack._GetMountPoint
0000000002e52cc4  160400b4  cbz      x22, #0x2e52d44
0000000002e52cc8  e30300aa  mov      x3, x0
0000000002e52ccc  e00316aa  mov      x0, x22
0000000002e52cd0  e10317aa  mov      x1, x23
0000000002e52cd4  e20318aa  mov      x2, x24
0000000002e52cd8  e40315aa  mov      x4, x21
0000000002e52cdc  e50313aa  mov      x5, x19
0000000002e52ce0  e60314aa  mov      x6, x20
0000000002e52ce4  e7031faa  mov      x7, xzr
0000000002e52ce8  ed5add97  bl       #0x25a989c ; Torappu.Battle.BattleController.CreateProjectile
0000000002e52cec  68424939  ldrb     w8, [x19, #0x250]
0000000002e52cf0  f40300aa  mov      x20, x0
0000000002e52cf4  c8010034  cbz      w8, #0x2e52d2c
0000000002e52cf8  e00313aa  mov      x0, x19
0000000002e52cfc  e1031faa  mov      x1, xzr
0000000002e52d00  8ff1db97  bl       #0x254f33c ; Torappu.Battle.Ability.get_owner
0000000002e52d04  000200b4  cbz      x0, #0x2e52d44
0000000002e52d08  e1031faa  mov      x1, xzr
0000000002e52d0c  935ce097  bl       #0x2669f58 ; Torappu.Battle.Entity.get_eventPool
0000000002e52d10  a00100b4  cbz      x0, #0x2e52d44
0000000002e52d14  a8c204f0  adrp     x8, #0xc6a9000
0000000002e52d18  084d40f9  ldr      x8, [x8, #0x98]
0000000002e52d1c  01058052  mov      w1, #0x28
0000000002e52d20  e20314aa  mov      x2, x20
0000000002e52d24  030140f9  ldr      x3, [x8]
0000000002e52d28  4a95ee94  bl       #0x69f8250
0000000002e52d2c  e00314aa  mov      x0, x20
0000000002e52d30  f37b43a9  ldp      x19, x30, [sp, #0x30]
0000000002e52d34  f55342a9  ldp      x21, x20, [sp, #0x20]
0000000002e52d38  f75b41a9  ldp      x23, x22, [sp, #0x10]
0000000002e52d3c  f80744f8  ldr      x24, [sp], #0x40
0000000002e52d40  c0035fd6  ret      
0000000002e52d44  50add497  bl       #0x237e284
