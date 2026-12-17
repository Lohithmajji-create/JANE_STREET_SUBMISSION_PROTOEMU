
from assembler.parser import parse
from assembler.encoder import Encoder
from assembler.symbol_table import SymbolTable

source = """
.program encoder_verification

set x, 5
set pins, 1
set pindirs, 1

jmp 0
jmp x-- 0
jmp !x 0

wait 1 gpio 2
wait 0 pin 3
wait 1 irq 0

in pins, 8
in x, 16
in y, 32

out pins, 8
out x, 16
out pindirs, 32

push block
push iffull block
push noblock

pull block
pull ifempty block
pull noblock

mov y, x
mov x, invert y
mov y, bit_reverse x

irq set 0
irq wait 1
irq clear 2
irq nowait 3

nop
"""

# Expected machine codes in instruction order.
expected = [
    0xE025,  # SET X, 5
    0xE001,  # SET PINS, 1
    0xE081,  # SET PINDIRS, 1

    0x0000,  # JMP ALWAYS, 0
    0x0040,  # JMP X--, 0
    0x0020,  # JMP !X, 0

    0x2082,  # WAIT 1 GPIO 2
    0x2023,  # WAIT 0 PIN 3
    0x20C0,  # WAIT 1 IRQ 0

    0x4008,  # IN PINS, 8
    0x4030,  # IN X, 16
    0x4040,  # IN Y, 32

    0x6008,  # OUT PINS, 8
    0x6030,  # OUT X, 16
    0x6080,  # OUT PINDIRS, 32

    0x8020,  # PUSH BLOCK
    0x8060,  # PUSH IFFULL BLOCK
    0x8000,  # PUSH NOBLOCK

    0x80A0,  # PULL BLOCK
    0x80E0,  # PULL IFEMPTY BLOCK
    0x8080,  # PULL NOBLOCK

    0xA041,  # MOV Y, X
    0xA02A,  # MOV X, INVERT Y
    0xA051,  # MOV Y, BIT_REVERSE X

    0xC000,  # IRQ SET 0
    0xC021,  # IRQ WAIT 1
    0xC042,  # IRQ CLEAR 2
    0xC003,  # IRQ NOWAIT 3

    0xA042,  # NOP = MOV Y, Y
]

print("Starting encoder verification...")

program = parse(source)

instructions = [
    statement
    for statement in program.statements
    if hasattr(statement, "mnemonic")
]

print("Instructions parsed:", len(instructions))
print("Expected instructions:", len(expected))

assert len(instructions) == len(expected), (
    "Instruction count mismatch"
)

encoder = Encoder(symbol_table=SymbolTable())

passed = 0
for instruction in instructions:
    if instruction.mnemonic.lower() == "wait":
        print("WAIT operands:", instruction.operands)
for index, (instruction, expected_word) in enumerate(
    zip(instructions, expected), start=1
):
    actual_word = encoder.encode(instruction)

    status = "PASS" if actual_word == expected_word else "FAIL"

    print(
        f"{index:02d}. {instruction.mnemonic.upper():5} "
        f"{str(instruction.operands):25} "
        f"Expected: 0x{expected_word:04X} "
        f"Actual: 0x{actual_word:04X} "
        f"{status}"
    )

    assert actual_word == expected_word, (
        f"Encoding mismatch at instruction {index}"
    )

    passed += 1

print(f"\nSUCCESS: {passed}/{len(expected)} tests passed.")
