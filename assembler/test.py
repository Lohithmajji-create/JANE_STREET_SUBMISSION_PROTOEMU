
from assembler.parser import parse
from assembler.encoder import Encoder
from assembler.symbol_table import SymbolTable

source = """
.program encoder_test

set x, 5
set pins, 1
in pins, 8
out pins, 8
mov y, x
push block
pull block
jmp always 0
irq set 0
nop
"""

program = parse(source)

symbols = SymbolTable()
encoder = Encoder(symbol_table=symbols)

print("\nPPE-ASIC ENCODER TEST")
print("=" * 45)

for statement in program.statements:

    if hasattr(statement, "mnemonic"):

        machine_code = encoder.encode(statement)

        print(
            f"{statement.mnemonic.upper():8} "
            f"Binary: {encoder.to_binary(machine_code)} "
            f"Hex: {encoder.to_hex(machine_code)}"
        )
