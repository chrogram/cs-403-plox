from .token_class import Token

# Placeholder for error function to be injected by lox.py
lox_runtime_error = None

class LoxRuntimeError(RuntimeError):
    def __init__(self, token: Token, message: str):
        super().__init__(message)
        self.token = token
    
    def __str__(self):
        return super().__str__()

class Return(RuntimeError):
    def __init__(self, value):
        super().__init__(None) # Disable default error message
        self.value = value