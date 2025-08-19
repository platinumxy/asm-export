from dataclasses import dataclass
from enum import Enum
from typing import Tuple, List

class OperandType(Enum):
    REGISTER = 0
    IMMEDIATE = 1
    ADDRESS = 2
    STACK_POINTER = 3

class Operand:
    typ: OperandType
    reg:  str | None
    imm:  int | None
    addr: int | None
    sp_offset: int | None

    def __init__(self, typ: OperandType, reg: str | None = None, imm: int | None = None, addr: int | None = None, sp_offset: int | None = None):
        self.typ = typ
        self.reg = reg
        self.imm = imm
        self.addr = addr
        self.sp_offset = sp_offset

    @staticmethod
    def load(type: int, value: str) -> 'Operand':
        typ = OperandType(type)
        if typ == OperandType.REGISTER:
            return Operand(typ, reg=value.replace("\\t", "\t").replace("\\\\", "\\"))  # type: ignore
        elif typ == OperandType.IMMEDIATE:
            return Operand(typ, imm=int(value, 16))
        elif typ == OperandType.ADDRESS:
            return Operand(typ, addr=int(value, 16))
        elif typ == OperandType.STACK_POINTER:
            return Operand(typ, sp_offset=int(value, 16))
        raise ValueError(f"Unknown operand type: {typ}")

    def save(self) -> Tuple[str, str]:
        ret: (str | int | None) = self.reg or self.imm or self.addr or self.sp_offset
        assert ret is not None, "Operand must have at least one non-None value"

        if isinstance(ret, str):
            ret = ret.replace("\\", "\\\\").replace("\t", "\\t")
        if isinstance(ret, int):
            ret = f"0x{ret:x}"

        return f"0x{self.typ.value:x}", ret

    def __str__(self):
        match self.typ:
            case OperandType.REGISTER:
                return f"{self.reg}"
            case OperandType.IMMEDIATE:
                return f"0x{self.imm:x}"
            case OperandType.ADDRESS:
                return f"[0x{self.addr:x}]"
            case OperandType.STACK_POINTER:
                return f"[sp - {self.sp_offset}]"
        return "<ERR>"
    
    

@dataclass
class Instruction:
    address: int
    length: int
    operation: str
    operands: list[Operand]

    def __init__(self, address: int, length: int, operation: str, operands: list[Operand]):
        self.address = address
        self.length = length
        self.operation = operation
        self.operands = operands

    def __str__(self):
        return f"{self.operation} {', '.join(str(op) for op in self.operands)}"

    @staticmethod
    def load(data: str):
        addr, length, operation, *opers = data.split("\t")
        return Instruction(
            address=int(addr, 16),
            length=int(length, 16),
            operation=operation,
            operands=[Operand.load(int(typ, 16), value) for typ, value in (op.split(",", 1) for op in opers)]
        )

    def export(self) -> str:
        # We trust no crazy person has created a asm instr with \t
        opers = "\t".join(map(lambda x: ",".join(x), (op.save() for op in self.operands)))
        return f"0x{self.address:x}\t0x{self.length:x}\t{self.operation}\t{opers}"



@dataclass
class Function:
    name: str 
    address: int
    byte_len: int
    instr_cnt: int
    instrs: List[Instruction]

    def __str__(self):
        return f"0x{self.address:x}\t{self.name}\t{self.byte_len}\t{self.instr_cnt}\n" + "\n".join(str(instr) for instr in self.instrs)

    def basic_form(self) -> str:
        return self.name + ":\n" + "\n".join(f"    {instr}" for instr in self.instrs)

    def export(self) -> Tuple[str, int, int, List[str]]:
        return (f"0x{self.address:x}", self.byte_len, self.instr_cnt, [instr.export() for instr in self.instrs])

    @staticmethod
    def load(data: str) -> 'Function':
        addr, name, byte_len, instr_cnt, *instrs = data.split("\t")
        return Function(
            name=name,
            address=int(addr, 16),
            byte_len=int(byte_len, 16),
            instr_cnt=int(instr_cnt, 16),
            instrs=[Instruction.load(instr) for instr in instrs]
        )

    @staticmethod
    def empty() -> "Function":
        return Function(
            name="",
            address=0,
            byte_len=0,
            instr_cnt=0,
            instrs=[]
        )
