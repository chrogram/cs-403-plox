import sys
from typing import List

from .interpreter import Interpreter, LoxRuntimeError
from .parser import Parser
from .resolver import Resolver
from .scanner import Scanner
from .token_class import Token

# Global error flags to avoid passing state through the whole call stack
had_error = False
had_runtime_error = False
interpreter = Interpreter()

def main(args: List[str]):
    """Main entry point for the Lox interpreter."""
    if len(args) > 1:
        print("Usage: plox [script]")
        sys.exit(64)
    elif len(args) == 1:
        run_file(args[0])
    else:
        run_prompt()

def run_file(path: str):
    """Executes a Lox script from a given file path."""
    try:
        with open(path, 'r', encoding='utf-8') as f:
            source = f.read()
        run(source)
        if had_error:
            sys.exit(65)
        if had_runtime_error:
            sys.exit(70)
    except FileNotFoundError:
        print(f"Error: Cannot find file at '{path}'")
        sys.exit(66)

def run_prompt():
    """Runs an interactive REPL session."""
    global had_error
    print("pLox REPL - Press Ctrl+C or Ctrl+D to exit")
    while True:
        try:
            line = input("> ")
            if not line:
                continue
            run(line, is_repl=True)
            had_error = False  # Reset error for the next line
        except (EOFError, KeyboardInterrupt):
            print("\nExiting.")
            break

def run(source: str, is_repl: bool = False):
    """Core function to scan, parse, and interpret source code."""
    scanner = Scanner(source)
    tokens = scanner.scan_tokens()
    
    parser = Parser(tokens)
    statements = parser.parse()

    if had_error:
        return

    resolver = Resolver(interpreter)
    resolver.resolve(statements)

    if had_error:
        return

    interpreter.interpret(statements, is_repl=is_repl)


def error(line: int, message: str):
    """Reports a static error at a given line."""
    report(line, "", message)

def error_token(token: Token, message: str):
    """Reports an error at the location of a specific token."""
    if token.token_type == "EOF":
        report(token.line, " at end", message)
    else:
        report(token.line, f" at '{token.lexeme}'", message)

def runtime_error(error: LoxRuntimeError):
    """Reports a runtime error."""
    global had_runtime_error
    print(f"{error}\n[line {error.token.line}]", file=sys.stderr)
    had_runtime_error = True

def report(line: int, where: str, message: str):
    """Helper function to format and print error messages."""
    global had_error
    print(f"[line {line}] Error{where}: {message}", file=sys.stderr)
    had_error = True

# Inject error handling functions into other modules to avoid circular imports
from . import lox_errors, parser, resolver, scanner
scanner.lox_error = error
parser.lox_error_token = error_token
resolver.lox_error_token = error_token
lox_errors.lox_runtime_error = runtime_error

if __name__ == "__main__":
    main(sys.argv[1:])