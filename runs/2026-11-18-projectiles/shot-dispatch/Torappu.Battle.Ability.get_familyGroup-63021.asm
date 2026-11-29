; candidate: Torappu.Battle.Ability.get_familyGroup
; image=Assembly-CSharp.dll metadata_id=63021 token=0x600f62e
; end is next mapped method entry or 16 KiB cap; not proven function boundary
; code view: static protected-slice reconstruction
000000000254f6a0  ff0301d1  sub      sp, sp, #0x40
000000000254f6a4  f55302a9  stp      x21, x20, [sp, #0x20]
000000000254f6a8  f37b03a9  stp      x19, x30, [sp, #0x30]
000000000254f6ac  f44905b0  adrp     x20, #0xce8c000
000000000254f6b0  950c05d0  adrp     x21, #0xc6e1000
000000000254f6b4  88826c39  ldrb     w8, [x20, #0xb20]
000000000254f6b8  b53644f9  ldr      x21, [x21, #0x868]
000000000254f6bc  f30300aa  mov      x19, x0
000000000254f6c0  c8000037  tbnz     w8, #0, #0x254f6d8
000000000254f6c4  800c05d0  adrp     x0, #0xc6e1000
000000000254f6c8  003444f9  ldr      x0, [x0, #0x868]
000000000254f6cc  a5baf897  bl       #0x237e160
000000000254f6d0  28008052  mov      w8, #1
000000000254f6d4  88822c39  strb     w8, [x20, #0xb20]
000000000254f6d8  a80240f9  ldr      x8, [x21]
000000000254f6dc  085d40f9  ldr      x8, [x8, #0xb8]
000000000254f6e0  001540f9  ldr      x0, [x8, #0x28]
000000000254f6e4  e00000b4  cbz      x0, #0x254f700
000000000254f6e8  e10313aa  mov      x1, x19
000000000254f6ec  f37b43a9  ldp      x19, x30, [sp, #0x30]
000000000254f6f0  f55342a9  ldp      x21, x20, [sp, #0x20]
000000000254f6f4  e2031faa  mov      x2, xzr
000000000254f6f8  ff030191  add      sp, sp, #0x40
000000000254f6fc  10a0a914  b        #0x4fb773c ; XLua.DelegateBridge.__Gen_Delegate_Imp2627
000000000254f700  e8030091  mov      x8, sp
000000000254f704  e00313aa  mov      x0, x19
000000000254f708  06000094  bl       #0x254f720 ; Torappu.Battle.Ability.get_options
000000000254f70c  e01f40b9  ldr      w0, [sp, #0x1c]
000000000254f710  f37b43a9  ldp      x19, x30, [sp, #0x30]
000000000254f714  f55342a9  ldp      x21, x20, [sp, #0x20]
000000000254f718  ff030191  add      sp, sp, #0x40
000000000254f71c  c0035fd6  ret      
