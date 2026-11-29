"""Read the supplied hash-pinned V079 instruction sites using their verified source slices."""
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM


def check_sites(image, groups, slices):
    decoder = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
    for group in groups.values():
        for address, expected in group.items():
            start = (address & ~65535) + 32768
            if start <= address < start + 16384:
                pos = address + slices[start]
                chunk = bytes(n ^ 0x18 for n in image[pos:pos+4])
            else:
                chunk = image[address:address+4]
            ins, = decoder.disasm(chunk, address)
            if (ins.mnemonic+" "+ins.op_str).strip() != expected:
                raise ValueError(f"原生指令不符 {address:#x} {ins.mnemonic} {ins.op_str}")
    return {group:{hex(k):v for k,v in rows.items()} for group,rows in groups.items()}
