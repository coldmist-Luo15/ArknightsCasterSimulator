; candidate: .ActionController._RunActions
; image=Assembly-CSharp.dll metadata_id=71454 token=0x601171f
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
000000000285bd8c  ffc304d1  sub      sp, sp, #0x130
000000000285bd90  fc5b10a9  stp      x28, x22, [sp, #0x100]
000000000285bd94  f55311a9  stp      x21, x20, [sp, #0x110]
000000000285bd98  f37b12a9  stp      x19, x30, [sp, #0x120]
000000000285bd9c  963105f0  adrp     x22, #0xce8e000
000000000285bda0  c8f65a39  ldrb     w8, [x22, #0x6bd]
000000000285bda4  f50302aa  mov      x21, x2
000000000285bda8  f303012a  mov      w19, w1
000000000285bdac  f40300aa  mov      x20, x0
000000000285bdb0  c8000037  tbnz     w8, #0, #0x285bdc8
000000000285bdb4  00f204f0  adrp     x0, #0xc69e000
000000000285bdb8  00b042f9  ldr      x0, [x0, #0x560]
000000000285bdbc  e988ec97  bl       #0x237e160
000000000285bdc0  28008052  mov      w8, #1
000000000285bdc4  c8f61a39  strb     w8, [x22, #0x6bd]
000000000285bdc8  ff7f00f9  str      xzr, [sp, #0xf8]
000000000285bdcc  802e40f9  ldr      x0, [x20, #0x58]
000000000285bdd0  a00a00b4  cbz      x0, #0x285bf24
000000000285bdd4  07dbff97  bl       #0x28529f0 ; Torappu.Battle.Projectile.get_context
000000000285bdd8  600a00b4  cbz      x0, #0x285bf24
000000000285bddc  e1031faa  mov      x1, xzr
000000000285bde0  438ef797  bl       #0x263f6ec ; Torappu.Battle.Context.BeginChangeGard
000000000285bde4  e07f00f9  str      x0, [sp, #0xf8]
000000000285bde8  812e40f9  ldr      x1, [x20, #0x58]
000000000285bdec  e0e30391  add      x0, sp, #0xf8
000000000285bdf0  e2031faa  mov      x2, xzr
000000000285bdf4  ce91f797  bl       #0x264052c ; .ChangeGuard.set_projectile
000000000285bdf8  802e40f9  ldr      x0, [x20, #0x58]
000000000285bdfc  800900b4  cbz      x0, #0x285bf2c
000000000285be00  94b0ff97  bl       #0x2848050 ; Torappu.Battle.Projectile.get_source
000000000285be04  e10300aa  mov      x1, x0
000000000285be08  e0e30391  add      x0, sp, #0xf8
000000000285be0c  e2031faa  mov      x2, xzr
000000000285be10  9190f797  bl       #0x2640054 ; .ChangeGuard.set_source
000000000285be14  08f204f0  adrp     x8, #0xc69e000
000000000285be18  08b142f9  ldr      x8, [x8, #0x560]
000000000285be1c  000140f9  ldr      x0, [x8]
000000000285be20  08e040b9  ldr      w8, [x0, #0xe0]
000000000285be24  48000035  cbnz     w8, #0x285be2c
000000000285be28  0e89ec97  bl       #0x237e260
000000000285be2c  e00315aa  mov      x0, x21
000000000285be30  e1031faa  mov      x1, xzr
000000000285be34  e2031faa  mov      x2, xzr
000000000285be38  b421bd95  bl       #0x97a4508
000000000285be3c  a0000036  tbz      w0, #0, #0x285be50
000000000285be40  802e40f9  ldr      x0, [x20, #0x58]
000000000285be44  e00700b4  cbz      x0, #0x285bf40
000000000285be48  dcbeff97  bl       #0x284b9b8 ; Torappu.Battle.Projectile.get_traceTarget
000000000285be4c  f50300aa  mov      x21, x0
000000000285be50  e0e30391  add      x0, sp, #0xf8
000000000285be54  e10315aa  mov      x1, x21
000000000285be58  e2031faa  mov      x2, xzr
000000000285be5c  b790f797  bl       #0x2640138 ; .ChangeGuard.set_target
000000000285be60  802e40f9  ldr      x0, [x20, #0x58]
000000000285be64  600600b4  cbz      x0, #0x285bf30
000000000285be68  d4beff97  bl       #0x284b9b8 ; Torappu.Battle.Projectile.get_traceTarget
000000000285be6c  e10300aa  mov      x1, x0
000000000285be70  e0e30391  add      x0, sp, #0xf8
000000000285be74  e2031faa  mov      x2, xzr
000000000285be78  6e92f797  bl       #0x2640830 ; .ChangeGuard.set_mainTarget
000000000285be7c  802e40f9  ldr      x0, [x20, #0x58]
000000000285be80  a00500b4  cbz      x0, #0x285bf34
000000000285be84  f3a6ff97  bl       #0x2845a50 ; Torappu.Battle.Projectile.get_ability
000000000285be88  e10300aa  mov      x1, x0
000000000285be8c  e0e30391  add      x0, sp, #0xf8
000000000285be90  e2031faa  mov      x2, xzr
000000000285be94  1b91f797  bl       #0x2640300 ; .ChangeGuard.set_ability
000000000285be98  881640f9  ldr      x8, [x20, #0x28]
000000000285be9c  e80400b4  cbz      x8, #0x285bf38
000000000285bea0  091940b9  ldr      w9, [x8, #0x18]
000000000285bea4  3f01136b  cmp      w9, w19
000000000285bea8  a9040054  b.ls     #0x285bf3c
000000000285beac  08cd338b  add      x8, x8, w19, sxtw #3
000000000285beb0  001140f9  ldr      x0, [x8, #0x20]
000000000285beb4  822a40f9  ldr      x2, [x20, #0x50]
000000000285beb8  e8230091  add      x8, sp, #8
000000000285bebc  81008052  mov      w1, #4
000000000285bec0  e3031faa  mov      x3, xzr
000000000285bec4  973a2494  bl       #0x316a920 ; Torappu.Battle.Action.ActionUtil.RunActions
000000000285bec8  e0e30391  add      x0, sp, #0xf8
000000000285becc  e1031faa  mov      x1, xzr
000000000285bed0  b492f797  bl       #0x26409a0 ; .ChangeGuard.Dispose
000000000285bed4  882e40f9  ldr      x8, [x20, #0x58]
000000000285bed8  680200b4  cbz      x8, #0x285bf24
000000000285bedc  094940f9  ldr      x9, [x8, #0x90]
000000000285bee0  290200b4  cbz      x9, #0x285bf24
000000000285bee4  2a1940b9  ldr      w10, [x9, #0x18]
000000000285bee8  5f01136b  cmp      w10, w19
000000000285beec  e9010054  b.ls     #0x285bf28
000000000285bef0  29cd338b  add      x9, x9, w19, sxtw #3
000000000285bef4  291140f9  ldr      x9, [x9, #0x20]
000000000285bef8  c90000b4  cbz      x9, #0x285bf10
000000000285befc  2a0d40f9  ldr      x10, [x9, #0x18]
000000000285bf00  202140f9  ldr      x0, [x9, #0x40]
000000000285bf04  221540f9  ldr      x2, [x9, #0x28]
000000000285bf08  e10308aa  mov      x1, x8
000000000285bf0c  40013fd6  blr      x10
000000000285bf10  f37b52a9  ldp      x19, x30, [sp, #0x120]
000000000285bf14  f55351a9  ldp      x21, x20, [sp, #0x110]
000000000285bf18  fc5b50a9  ldp      x28, x22, [sp, #0x100]
000000000285bf1c  ffc30491  add      sp, sp, #0x130
000000000285bf20  c0035fd6  ret      
000000000285bf24  d888ec97  bl       #0x237e284
000000000285bf28  d988ec97  bl       #0x237e28c
000000000285bf2c  d688ec97  bl       #0x237e284
000000000285bf30  d588ec97  bl       #0x237e284
000000000285bf34  d488ec97  bl       #0x237e284
000000000285bf38  d388ec97  bl       #0x237e284
000000000285bf3c  d488ec97  bl       #0x237e28c
000000000285bf40  d188ec97  bl       #0x237e284
000000000285bf44  0e000014  b        #0x285bf7c
000000000285bf48  0d000014  b        #0x285bf7c
000000000285bf4c  0c000014  b        #0x285bf7c
000000000285bf50  0b000014  b        #0x285bf7c
000000000285bf54  0a000014  b        #0x285bf7c
000000000285bf58  09000014  b        #0x285bf7c
000000000285bf5c  08000014  b        #0x285bf7c
000000000285bf60  07000014  b        #0x285bf7c
000000000285bf64  06000014  b        #0x285bf7c
000000000285bf68  05000014  b        #0x285bf7c
000000000285bf6c  04000014  b        #0x285bf7c
000000000285bf70  03000014  b        #0x285bf7c
000000000285bf74  02000014  b        #0x285bf7c
000000000285bf78  01000014  b        #0x285bf7c
000000000285bf7c  f50300aa  mov      x21, x0
000000000285bf80  3f040071  cmp      w1, #1
000000000285bf84  61010054  b.ne     #0x285bfb0
000000000285bf88  e00315aa  mov      x0, x21
000000000285bf8c  95bfd397  bl       #0x1d4bde0
000000000285bf90  160040f9  ldr      x22, [x0]
000000000285bf94  67c3d397  bl       #0x1d4cd30
000000000285bf98  e0e30391  add      x0, sp, #0xf8
000000000285bf9c  e1031faa  mov      x1, xzr
000000000285bfa0  8092f797  bl       #0x26409a0 ; .ChangeGuard.Dispose
000000000285bfa4  96f9ffb4  cbz      x22, #0x285bed4
000000000285bfa8  e00316aa  mov      x0, x22
000000000285bfac  742fee97  bl       #0x23e7d7c
000000000285bfb0  f6031faa  mov      x22, xzr
000000000285bfb4  02000014  b        #0x285bfbc
000000000285bfb8  f50300aa  mov      x21, x0
000000000285bfbc  e0e30391  add      x0, sp, #0xf8
000000000285bfc0  e1031faa  mov      x1, xzr
000000000285bfc4  7792f797  bl       #0x26409a0 ; .ChangeGuard.Dispose
000000000285bfc8  760000b5  cbnz     x22, #0x285bfd4
000000000285bfcc  e00315aa  mov      x0, x21
000000000285bfd0  40c3d397  bl       #0x1d4ccd0
000000000285bfd4  e00316aa  mov      x0, x22
000000000285bfd8  692fee97  bl       #0x23e7d7c
000000000285bfdc  53c9d397  bl       #0x1d4e528
