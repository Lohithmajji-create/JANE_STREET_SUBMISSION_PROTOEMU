
"""
PIO Protocol Emulator ASIC (PPE-ASIC)
Assembler - Pass 1

Calculates instruction addresses and builds the symbol table.
"""

from dataclasses import dataclass, field
from typing import List, Tuple

from assembler.parser import (
    ProgramNode,
    InstructionNode,
    LabelNode,
    DirectiveNode
)

from assembler.symbol_table import SymbolTable


# --------------------------------------------------
# Pass 1 Result
# --------------------------------------------------

@dataclass
class Pass1Result:
    symbol_table: SymbolTable
    instruction_addresses: List[Tuple[InstructionNode, int]] = field(
        default_factory=list
    )
    program_origin: int = 0
    instruction_count: int = 0


# --------------------------------------------------
# Pass 1 Assembler
# --------------------------------------------------

class Pass1Assembler:

    MEMORY_SIZE = 32

    def __init__(self):
        self.program_origin = 0
        self.symbol_table = SymbolTable()
        self.current_address = 0
        self.instruction_addresses = []

    # --------------------------------------------------
    # Main Pass 1 Function
    # --------------------------------------------------

    def assemble(self, program: ProgramNode) -> Pass1Result:

        for statement in program.statements:

            if isinstance(statement, LabelNode):
                self._process_label(statement)

            elif isinstance(statement, DirectiveNode):
                self._process_directive(statement)

            elif isinstance(statement, InstructionNode):
                self._process_instruction(statement)

        return Pass1Result(
            symbol_table=self.symbol_table,
            instruction_addresses=self.instruction_addresses,
            program_origin=self.program_origin,
            instruction_count=len(self.instruction_addresses)
        )

    # --------------------------------------------------
    # Label Processing
    # --------------------------------------------------

    def _process_label(self, label: LabelNode):

        self._validate_address()

        self.symbol_table.add_label(
            name=label.name,
            address=self.current_address,
            line=label.line
        )

    # --------------------------------------------------
    # Directive Processing
    # --------------------------------------------------

    def _process_directive(self, directive: DirectiveNode):

        name = directive.name
        args = directive.arguments

        if name == ".define":
            self._process_define(directive)

        elif name == ".origin":
            self._process_origin(directive)

        elif name in {
            ".program",
            ".side_set",
            ".wrap_target",
            ".wrap",
            ".lang_opt",
            ".pio_version"
        }:
            # These directives do not directly consume
            # instruction-memory locations.
            pass

        else:
            raise ValueError(
                f"Unsupported directive '{name}' "
                f"at line {directive.line}"
            )

    # --------------------------------------------------
    # Constant Definition
    # --------------------------------------------------

    def _process_define(self, directive: DirectiveNode):

        if len(directive.arguments) != 1:
            raise ValueError(
                f"Invalid .define directive at line {directive.line}"
            )

        definition = directive.arguments[0].split(None, 1)

        if len(definition) != 2:
            raise ValueError(
                f"Expected '.define NAME VALUE' "
                f"at line {directive.line}"
            )

        name, value_text = definition

        value = self._parse_integer(
            value_text,
            directive.line
        )

        self.symbol_table.add_constant(
            name=name,
            value=value,
            line=directive.line
        )

    # --------------------------------------------------
    # Program Origin
    # --------------------------------------------------

    def _process_origin(self, directive: DirectiveNode):

        if len(directive.arguments) != 1:
            raise ValueError(
                f"Invalid .origin directive at line {directive.line}"
            )

        origin = self._parse_integer(
            directive.arguments[0],
            directive.line
        )

        if not 0 <= origin < self.MEMORY_SIZE:
            raise ValueError(
                f"Program origin must be between 0 and 31 "
                f"at line {directive.line}"
            )

        self.current_address = origin
        self.program_origin = origin

    # --------------------------------------------------
    # Instruction Processing
    # --------------------------------------------------

    def _process_instruction(self, instruction: InstructionNode):

        self._validate_address()

        self.instruction_addresses.append(
            (instruction, self.current_address)
        )

        # Every PIO instruction occupies one 16-bit word.
        # NOP is also one instruction after pseudo expansion.
        self.current_address += 1

    # --------------------------------------------------
    # Address Validation
    # --------------------------------------------------

    def _validate_address(self):

        if not 0 <= self.current_address < self.MEMORY_SIZE:
            raise ValueError(
                "PIO instruction memory limit exceeded "
                "(32 instruction locations)"
            )

    # --------------------------------------------------
    # Integer Parsing
    # --------------------------------------------------

    @staticmethod
    def _parse_integer(value: str, line: int) -> int:

        try:
            return int(value, 0)

        except ValueError as error:
            raise ValueError(
                f"Invalid integer '{value}' at line {line}"
            ) from error


# --------------------------------------------------
# Convenience Function
# --------------------------------------------------

def first_pass(program: ProgramNode) -> Pass1Result:

    assembler = Pass1Assembler()
    return assembler.assemble(program)
