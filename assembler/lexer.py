from dataclasses import dataclass
from typing import List
import re

@dataclass
class Token:
    type: str
    value: str
    line: int
    column: int

    def __repr__(self):
        return (
            f"Token({self.type}, {self.value!r}, "
            f"line={self.line}, column={self.column})"
        )



# Reserved Words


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

REGISTERS = {
    "x", "y", "pins", "pindirs",
    "isr", "osr", "pc", "exec",
    "null", "status"
}

CONDITIONS = {
    "always", "!x", "x--",
    "!y", "y--", "x!=y",
    "pin", "!osre"
}

KEYWORDS = {
    "gpio", "pin", "irq",
    "rel", "iffull", "ifempty",
    "block", "noblock",
    "clear", "wait", "nowait",
    "set", "optional"
}


# Lexer


class Lexer:

    def __init__(self, source: str):
        self.source = source
        self.tokens: List[Token] = []

    def tokenize(self) -> List[Token]:

        lines = self.source.splitlines()

        for line_number, line in enumerate(lines, start=1):
            self._tokenize_line(line, line_number)

        self.tokens.append(
            Token("EOF", "", len(lines) + 1, 1)
        )

        return self.tokens

   
    # Tokenize Individual Line
   

    def _tokenize_line(self, line: str, line_number: int):

        # Remove comments while preserving quoted strings.
        line = re.split(r"[#;]", line, maxsplit=1)[0]

        position = 0

        while position < len(line):

            char = line[position]

            # Ignore whitespace
            if char.isspace():
                position += 1
                continue

            column = position + 1
            remaining = line[position:]

            # Label: label_name:
            label_match = re.match(
                r"[A-Za-z_][A-Za-z0-9_]*\s*:",
                remaining
            )

            if label_match:
                value = label_match.group().strip()[:-1]

                self.tokens.append(
                    Token("LABEL", value, line_number, column)
                )

                position += label_match.end()
                continue

            # Directives
            directive_match = re.match(
                r"\.[A-Za-z_][A-Za-z0-9_]*",
                remaining
            )

            if directive_match:
                value = directive_match.group()

                if value.lower() not in DIRECTIVES:
                    raise SyntaxError(
                        f"Unknown directive '{value}' "
                        f"at line {line_number}"
                    )

                self.tokens.append(
                    Token("DIRECTIVE", value.lower(),
                          line_number, column)
                )

                position += directive_match.end()
                continue
            # JMP conditions
            condition_match = re.match(
               r"!osre|!x|!y|x--|y--|x!=y",
                remaining
            )

            if condition_match:
                value = condition_match.group()

                self.tokens.append(
                   Token("CONDITION", value, line_number, column)
                         )

                position += condition_match.end()
                continue

            # Multi-character operators and conditions
            operator_match = re.match(
                r"!=|--|==|<=|>=",
                remaining
            )

            if operator_match:
                value = operator_match.group()

                self.tokens.append(
                    Token("OPERATOR", value, line_number, column)
                )

                position += operator_match.end()
                continue

            # Negative numbers and integer literals
            number_match = re.match(
                r"-?(?:0[xX][0-9a-fA-F]+|"
                r"0[bB][01]+|"
                r"\d+)",
                remaining
            )

            if number_match:
                value = number_match.group()

                self.tokens.append(
                    Token("NUMBER", value, line_number, column)
                )

                position += number_match.end()
                continue

            # Identifiers
            identifier_match = re.match(
                r"[A-Za-z_][A-Za-z0-9_]*",
                remaining
            )

            if identifier_match:
                value = identifier_match.group()
                lower_value = value.lower()

                if lower_value in INSTRUCTIONS:
                    token_type = "INSTRUCTION"

                elif lower_value in CONDITIONS:
                    token_type = "CONDITION"

                elif lower_value in REGISTERS:
                    token_type = "REGISTER"

                elif lower_value in KEYWORDS:
                    token_type = "KEYWORD"

                else:
                    token_type = "IDENTIFIER"

                self.tokens.append(
                    Token(token_type, lower_value,
                          line_number, column)
                )

                position += identifier_match.end()
                continue

            # Single-character symbols
            symbols = {
                ",": "COMMA",
                ":": "COLON",
                "+": "OPERATOR",
                "-": "OPERATOR",
                "*": "OPERATOR",
                "/": "OPERATOR",
                "(": "LPAREN",
                ")": "RPAREN"
            }

            if char in symbols:
                self.tokens.append(
                    Token(symbols[char], char,
                          line_number, column)
                )

                position += 1
                continue

            raise SyntaxError(
                f"Unexpected character '{char}' "
                f"at line {line_number}, column {column}"
            )



# Convenience Function


def tokenize(source: str) -> List[Token]:
    lexer = Lexer(source)
    return lexer.tokenize()