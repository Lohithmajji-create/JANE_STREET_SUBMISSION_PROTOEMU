
"""
PIO Protocol Emulator ASIC (PPE-ASIC)
Assembler - Symbol Table

Stores labels, constants and program symbols.
"""

from dataclasses import dataclass
from typing import Dict, Optional


@dataclass
class Symbol:
    name: str
    value: int
    symbol_type: str
    line: int


class SymbolTable:

    def __init__(self):
        self.symbols: Dict[str, Symbol] = {}

    
    # Add Symbol
    

    def add(
        self,
        name: str,
        value: int,
        symbol_type: str,
        line: int = 0
    ) -> None:

        name = name.lower()

        if name in self.symbols:
            raise ValueError(
                f"Duplicate symbol '{name}' at line {line}"
            )

        self.symbols[name] = Symbol(
            name=name,
            value=value,
            symbol_type=symbol_type,
            line=line
        )

    
    # Add Label
    

    def add_label(self, name: str, address: int, line: int = 0):

        self.add(
            name=name,
            value=address,
            symbol_type="label",
            line=line
        )

    
    # Add Constant
    

    def add_constant(self, name: str, value: int, line: int = 0):

        self.add(
            name=name,
            value=value,
            symbol_type="constant",
            line=line
        )

    
    # Lookup Symbol
    

    def lookup(self, name: str) -> Optional[Symbol]:

        return self.symbols.get(name.lower())

    
    # Resolve Symbol
    

    def resolve(self, name: str) -> int:

        symbol = self.lookup(name)

        if symbol is None:
            raise ValueError(
                f"Undefined symbol: '{name}'"
            )

        return symbol.value

    
    # Check Symbol
    

    def exists(self, name: str) -> bool:

        return name.lower() in self.symbols

    
    # Display Symbols
    

    def display(self):

        for symbol in self.symbols.values():

            print(
                f"{symbol.name:20} "
                f"{symbol.symbol_type:10} "
                f"{symbol.value}"
            )
