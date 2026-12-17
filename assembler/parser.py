
"""
PIO Protocol Emulator ASIC (PPE-ASIC)
Assembler - Syntax Parser

Consumes lexer tokens and generates an Abstract Syntax Tree (AST).
"""

from dataclasses import dataclass, field
from typing import List, Optional

from assembler.lexer import Lexer, Token



# AST Node Definitions


@dataclass
class ASTNode:
    line: int


@dataclass
class ProgramNode(ASTNode):
    statements: List[ASTNode] = field(default_factory=list)


@dataclass
class InstructionNode(ASTNode):
    mnemonic: str
    operands: List[str] = field(default_factory=list)


@dataclass
class LabelNode(ASTNode):
    name: str


@dataclass
class DirectiveNode(ASTNode):
    name: str
    arguments: List[str] = field(default_factory=list)



# Parser


class Parser:

    INSTRUCTIONS = {
        "jmp", "wait", "in", "out",
        "push", "pull", "mov", "irq",
        "set", "nop"
    }

    DIRECTIVES = {
        ".program",
        ".define",
        ".origin",
        ".side_set",
        ".wrap_target",
        ".wrap",
        ".lang_opt",
        ".pio_version"
    }

    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.position = 0

    
    # Main Parsing Function
    

    def parse(self) -> ProgramNode:

        program = ProgramNode(line=1)

        current_line = []

        for token in self.tokens:

            if token.type == "EOF":
                break

            if current_line and token.line != current_line[0].line:
                statement = self._parse_line(current_line)

                if statement is not None:
                    if isinstance(statement, list):
                        program.statements.extend(statement)
                    else:
                        program.statements.append(statement)

                current_line = []

            current_line.append(token)

        if current_line:
            statement = self._parse_line(current_line)

            if statement is not None:
                if isinstance(statement, list):
                    program.statements.extend(statement)
                else:
                    program.statements.append(statement)

        return program

    
    # Parse Individual Source Line
    

    def _parse_line(self, tokens: List[Token]):

        if not tokens:
            return None

        statements = []
        remaining = tokens

        # Handle labels
        if remaining[0].type == "LABEL":

            label = remaining[0]

            statements.append(
                LabelNode(
                    name=label.value,
                    line=label.line
                )
            )

            remaining = remaining[1:]

            if not remaining:
                return statements

        first = remaining[0]

        # Handle directives
        if first.type == "DIRECTIVE":

            if first.value not in self.DIRECTIVES:
                self._error(first, "Unknown directive")

            arguments = self._extract_arguments(remaining[1:])

            statements.append(
                DirectiveNode(
                    name=first.value,
                    arguments=arguments,
                    line=first.line
                )
            )

            return statements if len(statements) > 1 else statements[0]

        # Handle instructions
        if first.type == "INSTRUCTION":

            mnemonic = first.value.lower()

            if mnemonic not in self.INSTRUCTIONS:
                self._error(first, "Unknown instruction")

            operands = self._parse_operands(
                mnemonic,
                remaining[1:]
            )

            statements.append(
                InstructionNode(
                    mnemonic=mnemonic,
                    operands=operands,
                    line=first.line
                )
            )

            return statements if len(statements) > 1 else statements[0]

        self._error(first, "Expected an instruction, directive or label")

    
    # Operand Parsing
    

    def _parse_operands(
        self,
        mnemonic: str,
        tokens: List[Token]
    ) -> List[str]:

        if not tokens:
            return []
        if mnemonic.lower() in ("irq","wait","push","pull","mov"):
            return [
                token.value
                for token in tokens
               if token.type != "COMMA"
            ]
        # JMP has a condition followed by a target.
        if mnemonic == "jmp":
            return self._parse_jmp_operands(tokens)

        operands = []
        current = []

        for token in tokens:

            if token.type == "COMMA":

                if not current:
                    self._error(token, "Empty operand")

                operands.append(self._tokens_to_text(current))
                current = []

            else:
                current.append(token)

        if current:
            operands.append(self._tokens_to_text(current))

        return operands

    
    # JMP Operand Handling
    

    def _parse_jmp_operands(self, tokens: List[Token]) -> List[str]:

        values = [token.value for token in tokens]

        # JMP without an explicit condition:
        # jmp target
        if len(values) == 1:
            return ["always", values[0]]

        # Handle x-- and y-- when lexer emits separate tokens.
        if (
            len(values) >= 3
            and values[0] in {"x", "y"}
            and values[1] == "--"
        ):
            condition = values[0] + values[1]
            target = self._tokens_to_text(tokens[2:])
            return [condition, target]

        # Handle conditions already emitted as one token.
        if values[0] in {
            "!x", "x--", "!y", "y--",
            "x!=y", "pin", "!osre", "always"
        }:
            target = self._tokens_to_text(tokens[1:])
            return [values[0], target]

        # Handle x != y when the lexer separates the operators.
        if len(values) >= 3 and values[:3] == ["x", "!=", "y"]:
            target = self._tokens_to_text(tokens[3:])
            return ["x!=y", target]

        # Conditions with a leading ! require lexer support.
        if values[0] == "!":
            if len(values) < 2:
                self._error(tokens[0], "Incomplete JMP condition")

            condition = "!" + values[1]
            target = self._tokens_to_text(tokens[2:])
            return [condition, target]

        # A two-part JMP expression without a recognized
        # condition is treated as condition and target.
        return [
            self._tokens_to_text(tokens[:1]),
            self._tokens_to_text(tokens[1:])
        ]

    
    # Convert Tokens to Text
    

    @staticmethod
    def _tokens_to_text(tokens: List[Token]) -> str:

      if not tokens:
        return ""

      result = tokens[0].value
      previous = tokens[0]

      for token in tokens[1:]:
        previous_end = previous.column + len(previous.value)

        if token.column > previous_end:
            result += " "

        result += token.value
        previous = token

      return result

    
    # Directive Argument Handling
    

    def _extract_arguments(self, tokens: List[Token]) -> List[str]:

        arguments = []
        current = []

        for token in tokens:

            if token.type == "COMMA":

                if current:
                    arguments.append(
                        self._tokens_to_text(current)
                    )
                    current = []

            else:
                current.append(token)

        if current:
            arguments.append(
                self._tokens_to_text(current)
            )

        return arguments

    
    # Error Handling
    

    @staticmethod
    def _error(token: Token, message: str):

        raise SyntaxError(
            f"{message} at line {token.line}, "
            f"column {token.column}: '{token.value}'"
        )



# Convenience Function


def parse(source: str) -> ProgramNode:

    lexer = Lexer(source)
    tokens = lexer.tokenize()

    parser = Parser(tokens)
    return parser.parse()
