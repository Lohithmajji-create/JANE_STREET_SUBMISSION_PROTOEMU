
"""
PIO Protocol Emulator ASIC (PPE-ASIC)
Assembler - Instruction Encoder

Converts parsed PIO instructions into 16-bit machine words.
"""

import json
from pathlib import Path




# ISA Definition Loader


class Encoder:

    def __init__(self, isa_file=None, symbol_table=None):

        if isa_file is None:
            isa_file = (
                Path(__file__).resolve().parent.parent
                / "isa"
                / "opcode_definition.json"
            )

        with open(isa_file, "r", encoding="utf-8") as file:
            self.isa = json.load(file)

        self.instructions = self.isa["instructions"]
        self.symbol_table = symbol_table

        self.opcodes = {
            name: int(data["opcode"], 2)
            for name, data in self.instructions.items()
        }

    
    # Utility Functions
    

    @staticmethod
    def parse_number(value):

        try:
            return int(value, 0)
        except ValueError:
            return None

    def resolve_value(self, value):

        number = self.parse_number(value)

        if number is not None:
            return number

        if self.symbol_table is not None:
            return self.symbol_table.resolve(value)

        raise ValueError(f"Unresolved symbol: {value}")

    @staticmethod
    def check_range(value, minimum, maximum, name):

        if not minimum <= value <= maximum:
            raise ValueError(
                f"{name} must be between {minimum} and {maximum}"
            )

    @staticmethod
    def field(value, width, name):

        Encoder.check_range(value, 0, (1 << width) - 1, name)
        return value

    @staticmethod
    def assemble_word(opcode, operand):

        word = (opcode << 13) | operand

        if not 0 <= word <= 0xFFFF:
            raise ValueError("Instruction exceeds 16 bits")

        return word

    
    # Instruction Dispatcher
    

    
    def encode(self, instruction):

        mnemonic = instruction.mnemonic.upper()
        operands = instruction.operands

     # NOP pseudo-instruction
        if mnemonic == "NOP":
            mnemonic = "MOV"
            operands = ["y", "y"]

        if mnemonic not in self.opcodes:
            raise ValueError(
            f"Unsupported instruction: {mnemonic}"
        )

        encoder_function = {
            "JMP": self.encode_jmp,
            "WAIT": self.encode_wait,
            "IN": self.encode_in,
            "OUT": self.encode_out,
            "PUSH": self.encode_push,
            "PULL": self.encode_pull,
            "MOV": self.encode_mov,
            "IRQ": self.encode_irq,
            "SET": self.encode_set
        }

        return encoder_function[mnemonic](operands)


    
    # JMP
    

    def encode_jmp(self, operands):

        conditions = {
            "always": 0b000,
            "!x": 0b001,
            "x--": 0b010,
            "!y": 0b011,
            "y--": 0b100,
            "x!=y": 0b101,
            "pin": 0b110,
            "!osre": 0b111
        }

        if len(operands) == 1:
            condition = "always"
            target = operands[0]

        elif len(operands) == 2:
            condition, target = operands

        else:
            raise ValueError("Invalid JMP operands")

        if condition not in conditions:
            raise ValueError(f"Invalid JMP condition: {condition}")

        address = self.field(
            self.resolve_value(target), 5, "JMP address"
        )

        operand = (conditions[condition] << 5) | address

        return self.assemble_word(self.opcodes["JMP"], operand)

    
    # WAIT
    

    def encode_wait(self, operands):

        sources = {
            "gpio": 0b00,
            "pin": 0b01,
            "irq": 0b10
        }

        if len(operands) not in (3, 4):
            raise ValueError("Syntax: wait polarity source index [rel]")

        polarity = self.resolve_value(operands[0])
        source = operands[1].lower()
        index = self.resolve_value(operands[2])

        self.field(polarity, 1, "WAIT polarity")

        if source not in sources:
            raise ValueError("Invalid WAIT source")

        if source == "irq" and len(operands) == 4:
            if operands[3].lower() != "rel":
                raise ValueError("Expected 'rel'")
            index |= 0b10000

        index = self.field(index, 5, "WAIT index")

        operand = (
            (polarity << 7)
            | (sources[source] << 5)
            | index
        )

        return self.assemble_word(self.opcodes["WAIT"], operand)

    
    # IN
    

    def encode_in(self, operands):

        sources = {
            "pins": 0b000,
            "x": 0b001,
            "y": 0b010,
            "null": 0b011,
            "isr": 0b110,
            "osr": 0b111
        }

        if len(operands) != 2:
            raise ValueError("Syntax: in source, bit_count")

        source = operands[0].lower()
        count = self.resolve_value(operands[1])

        if source not in sources:
            raise ValueError("Invalid IN source")

        self.check_range(count, 1, 32, "IN bit count")

        count = count & 0x1F

        operand = (sources[source] << 5) | count

        return self.assemble_word(self.opcodes["IN"], operand)

    
    # OUT
    

    def encode_out(self, operands):

        destinations = {
            "pins": 0b000,
            "x": 0b001,
            "y": 0b010,
            "null": 0b011,
            "pindirs": 0b100,
            "pc": 0b101,
            "isr": 0b110,
            "exec": 0b111
        }

        if len(operands) != 2:
            raise ValueError("Syntax: out destination, bit_count")

        destination = operands[0].lower()
        count = self.resolve_value(operands[1])

        if destination not in destinations:
            raise ValueError("Invalid OUT destination")

        self.check_range(count, 1, 32, "OUT bit count")

        count = count & 0x1F

        operand = (destinations[destination] << 5) | count

        return self.assemble_word(self.opcodes["OUT"], operand)

    
    # PUSH
    

    def encode_push(self, operands):

        if len(operands) > 2:
            raise ValueError("Invalid PUSH operands")

        if len(set(operands)) != len(operands):
            raise ValueError("Duplicate PUSH option")

        options = {item.lower() for item in operands}

        if not options <= {"iffull", "block", "noblock"}:
            raise ValueError("Invalid PUSH option")

        if "block" in options and "noblock" in options:
            raise ValueError("Conflicting PUSH options")

        if_full = int("iffull" in options)
        block = int("noblock" not in options)

        operand = (if_full << 6) | (block << 5)

        return self.assemble_word(self.opcodes["PUSH"], operand)

    
    # PULL
    

    def encode_pull(self, operands):

        if len(operands) > 2:
            raise ValueError("Invalid PULL operands")

        if len(set(operands)) != len(operands):
            raise ValueError("Duplicate PULL option")

        options = {item.lower() for item in operands}

        if not options <= {"ifempty", "block", "noblock"}:
            raise ValueError("Invalid PULL option")

        if "block" in options and "noblock" in options:
            raise ValueError("Conflicting PULL options")

        if_empty = int("ifempty" in options)
        block = int("noblock" not in options)

        operand = (1 << 7) | (if_empty << 6) | (block << 5)

        return self.assemble_word(self.opcodes["PULL"], operand)

    
    # MOV
    

    def encode_mov(self, operands):

        destinations = {
            "pins": 0b000,
            "x": 0b001,
            "y": 0b010,
            "exec": 0b100,
            "pc": 0b101,
            "isr": 0b110,
            "osr": 0b111
        }

        sources = {
            "pins": 0b000,
            "x": 0b001,
            "y": 0b010,
            "null": 0b011,
            "status": 0b101,
            "isr": 0b110,
            "osr": 0b111
        }

        operations = {
            "none": 0b00,
            "invert": 0b01,
            "bit_reverse": 0b10
        }

        if len(operands) == 2:
            destination, source = operands
            operation = "none"

        elif len(operands) == 3:
            destination, operation, source = operands
            operation = operation.lower()

        else:
            raise ValueError("Invalid MOV operands")

        destination = destination.lower()
        source = source.lower()

        if destination not in destinations:
            raise ValueError("Invalid MOV destination")

        if source not in sources:
            raise ValueError("Invalid MOV source")

        if operation not in operations:
            raise ValueError("Invalid MOV operation")

        operand = (
            (destinations[destination] << 5)
            | (operations[operation] << 3)
            | sources[source]
        )

        return self.assemble_word(self.opcodes["MOV"], operand)

    
    # IRQ
    

   
    
   
    def encode_irq(self, operands):
        if len(operands) not in (2, 3):
            raise ValueError("Invalid IRQ operands")

        mode = operands[0].lower()
        irq_index = self.resolve_value(operands[1])

        relative = (
            len(operands) == 3
            and operands[2].lower() == "rel"
        )

        if not 0 <= irq_index <= 7:
            raise ValueError("IRQ index must be between 0 and 7")

        clear_bit = 0
        wait_bit = 0

        if mode == "set" or mode == "nowait":
            pass
        elif mode == "wait":
            wait_bit = 1
        elif mode == "clear":
            clear_bit = 1
        else:
            raise ValueError(f"Invalid IRQ mode: {mode}")

        operand = (
            (clear_bit << 6)
            | (wait_bit << 5)
            | (int(relative) << 4)
            | irq_index
        )

        return self.assemble_word(self.opcodes["IRQ"], operand)


    
    # SET
    

    def encode_set(self, operands):

        destinations = {
            "pins": 0b000,
            "x": 0b001,
            "y": 0b010,
            "pindirs": 0b100
        }

        if len(operands) != 2:
            raise ValueError("Syntax: set destination, value")

        destination = operands[0].lower()
        data = self.resolve_value(operands[1])

        if destination not in destinations:
            raise ValueError("Invalid SET destination")

        data = self.field(data, 5, "SET data")

        operand = (destinations[destination] << 5) | data

        return self.assemble_word(self.opcodes["SET"], operand)

    
    # Binary Representation
    

    @staticmethod
    def to_binary(word):

        return format(word, "016b")

    @staticmethod
    def to_hex(word):

        return f"0x{word:04X}"
