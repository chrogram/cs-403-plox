import time
from typing import List, Any
from .expr import Expr, Assign, Binary, Call, Get, Grouping, Literal, Logical, Set, Super, This, Unary, Variable, Visitor as ExprVisitor
from .stmt import Stmt, Block, Class, Expression, Function, If, Print, Return, Var, While, Visitor as StmtVisitor
from .token_type import TokenType
from .token_class import Token
from .environment import Environment
from .lox_errors import LoxRuntimeError, Return
from .lox_types import LoxCallable, LoxFunction, LoxClass, LoxInstance

class Clock(LoxCallable):
    def arity(self) -> int:
        return 0

    def call(self, interpreter, arguments: List) -> float:
        return time.time()
    
    def __str__(self) -> str:
        return "<native fn>"

class Interpreter(ExprVisitor, StmtVisitor):
    def __init__(self):
        self.globals = Environment()
        self.environment = self.globals
        self.locals: dict[Expr, int] = {}
        self.globals.define("clock", Clock())

    def interpret(self, statements: List[Stmt], is_repl: bool = False):
        try:
            for stmt in statements:
                # In REPL mode, if the statement is an expression, print its value
                if is_repl and isinstance(stmt, Expression):
                    result = self._evaluate(stmt.expression)
                    if result is not None:
                        print(self._stringify(result))
                else:
                    self._execute(stmt)
        except LoxRuntimeError as e:
            from .lox import runtime_error
            runtime_error(e)

    def visit_literal_expr(self, expr: Literal) -> Any:
        return expr.value

    def visit_logical_expr(self, expr: Logical) -> Any:
        left = self._evaluate(expr.left)
        if expr.operator.token_type == TokenType.OR:
            if self._is_truthy(left): return left
        else: # AND
            if not self._is_truthy(left): return left
        return self._evaluate(expr.right)

    def visit_set_expr(self, expr: Set):
        obj = self._evaluate(expr.obj)
        if not isinstance(obj, LoxInstance):
            raise LoxRuntimeError(expr.name, "Only instances have fields.")
        
        value = self._evaluate(expr.value)
        obj.set(expr.name, value)
        return value
    
    def visit_super_expr(self, expr: Super):
        distance = self.locals.get(expr)
        superclass: LoxClass = self.environment.get_at(distance, "super")
        obj: LoxInstance = self.environment.get_at(distance - 1, "this")
        method = superclass.find_method(expr.method.lexeme)

        if method is None:
            raise LoxRuntimeError(expr.method, f"Undefined property '{expr.method.lexeme}'.")
        
        return method.bind(obj)

    def visit_this_expr(self, expr: This):
        return self._look_up_variable(expr.keyword, expr)

    def visit_grouping_expr(self, expr: Grouping) -> Any:
        return self._evaluate(expr.expression)

    def visit_unary_expr(self, expr: Unary) -> Any:
        right = self._evaluate(expr.right)
        op_type = expr.operator.token_type

        if op_type == TokenType.MINUS:
            self._check_number_operand(expr.operator, right)
            return -float(right)
        if op_type == TokenType.BANG:
            return not self._is_truthy(right)
        
        return None # Unreachable

    def visit_binary_expr(self, expr: Binary) -> Any:
        left = self._evaluate(expr.left)
        right = self._evaluate(expr.right)
        op_type = expr.operator.token_type

        if op_type == TokenType.GREATER:
            self._check_number_operands(expr.operator, left, right)
            return float(left) > float(right)
        if op_type == TokenType.GREATER_EQUAL:
            self._check_number_operands(expr.operator, left, right)
            return float(left) >= float(right)
        if op_type == TokenType.LESS:
            self._check_number_operands(expr.operator, left, right)
            return float(left) < float(right)
        if op_type == TokenType.LESS_EQUAL:
            self._check_number_operands(expr.operator, left, right)
            return float(left) <= float(right)
        if op_type == TokenType.BANG_EQUAL: return not self._is_equal(left, right)
        if op_type == TokenType.EQUAL_EQUAL: return self._is_equal(left, right)
        if op_type == TokenType.MINUS:
            self._check_number_operands(expr.operator, left, right)
            return float(left) - float(right)
        if op_type == TokenType.SLASH:
            self._check_number_operands(expr.operator, left, right)
            if float(right) == 0:
                raise LoxRuntimeError(expr.operator, "Division by zero.")
            return float(left) / float(right)
        if op_type == TokenType.STAR:
            self._check_number_operands(expr.operator, left, right)
            return float(left) * float(right)
        if op_type == TokenType.PLUS:
            if isinstance(left, float) and isinstance(right, float):
                return left + right
            if isinstance(left, str) and isinstance(right, str):
                return left + right
            raise LoxRuntimeError(expr.operator, "Operands must be two numbers or two strings.")
        
        # Bitwise shift operators
        if op_type in (TokenType.SHIFT_LEFT, TokenType.SHIFT_RIGHT, TokenType.TRIPLE_SHIFT):
            self._check_number_operands(expr.operator, left, right)
            l, r = int(left), int(right)
            if op_type == TokenType.SHIFT_LEFT: return float(l << r)
            if op_type == TokenType.SHIFT_RIGHT: return float(l >> r)
            # Python's >> is an arithmetic shift. For logical shift on negative numbers:
            if op_type == TokenType.TRIPLE_SHIFT: return float((l % 0x100000000) >> r)

        return None # Unreachable
    
    def visit_call_expr(self, expr: Call):
        callee = self._evaluate(expr.callee)
        
        args = [self._evaluate(arg) for arg in expr.arguments]

        if not isinstance(callee, LoxCallable):
            raise LoxRuntimeError(expr.paren, "Can only call functions and classes.")

        if len(args) != callee.arity():
            raise LoxRuntimeError(expr.paren, f"Expected {callee.arity()} arguments but got {len(args)}.")

        return callee.call(self, args)
    
    def visit_get_expr(self, expr: Get):
        obj = self._evaluate(expr.obj)
        if isinstance(obj, LoxInstance):
            return obj.get(expr.name)
        raise LoxRuntimeError(expr.name, "Only instances have properties.")

    def visit_variable_expr(self, expr: Variable) -> Any:
        return self._look_up_variable(expr.name, expr)

    def _look_up_variable(self, name: Token, expr: Expr):
        distance = self.locals.get(expr)
        if distance is not None:
            return self.environment.get_at(distance, name.lexeme)
        else:
            return self.globals.get(name)

    def visit_assign_expr(self, expr: Assign) -> Any:
        value = self._evaluate(expr.value)
        distance = self.locals.get(expr)
        if distance is not None:
            self.environment.assign_at(distance, expr.name, value)
        else:
            self.globals.assign(expr.name, value)
        return value

    def _check_number_operand(self, operator: Token, operand: Any):
        if isinstance(operand, float): return
        raise LoxRuntimeError(operator, "Operand must be a number.")

    def _check_number_operands(self, operator: Token, left: Any, right: Any):
        if isinstance(left, float) and isinstance(right, float): return
        raise LoxRuntimeError(operator, "Operands must be numbers.")

    def _is_truthy(self, obj: Any) -> bool:
        return obj is not None and obj is not False

    def _is_equal(self, a: Any, b: Any) -> bool:
        return a == b

    def _stringify(self, obj: Any) -> str:
        if obj is None: return "nil"
        if isinstance(obj, float):
            text = str(obj)
            if text.endswith(".0"):
                return text[:-2]
            return text
        return str(obj)

    def _evaluate(self, expr: Expr) -> Any:
        return expr.accept(self)

    def _execute(self, stmt: Stmt):
        stmt.accept(self)
    
    def resolve(self, expr: Expr, depth: int):
        self.locals[expr] = depth

    def execute_block(self, statements: List[Stmt], environment: Environment):
        previous = self.environment
        try:
            self.environment = environment
            for stmt in statements:
                self._execute(stmt)
        finally:
            self.environment = previous

    def visit_block_stmt(self, stmt: Block):
        self.execute_block(stmt.statements, Environment(self.environment))

    def visit_class_stmt(self, stmt: Class):
        superclass = None
        if stmt.superclass is not None:
            superclass = self._evaluate(stmt.superclass)
            if not isinstance(superclass, LoxClass):
                raise LoxRuntimeError(stmt.superclass.name, "Superclass must be a class.")

        self.environment.define(stmt.name.lexeme, None)
        
        if stmt.superclass is not None:
            self.environment = Environment(self.environment)
            self.environment.define("super", superclass)

        methods = {method.name.lexeme: LoxFunction(method, self.environment, method.name.lexeme == "init") 
                   for method in stmt.methods}
        
        klass = LoxClass(stmt.name.lexeme, superclass, methods)
        
        if superclass is not None:
            self.environment = self.environment.enclosing

        self.environment.assign(stmt.name, klass)

    def visit_expression_stmt(self, stmt: Expression):
        self._evaluate(stmt.expression)
    
    def visit_function_stmt(self, stmt: Function):
        function = LoxFunction(stmt, self.environment, is_initializer=False)
        self.environment.define(stmt.name.lexeme, function)

    def visit_if_stmt(self, stmt: If):
        if self._is_truthy(self._evaluate(stmt.condition)):
            self._execute(stmt.then_branch)
        elif stmt.else_branch is not None:
            self._execute(stmt.else_branch)

    def visit_print_stmt(self, stmt: Print):
        value = self._evaluate(stmt.expression)
        print(self._stringify(value))

    def visit_return_stmt(self, stmt: Return):
        value = self._evaluate(stmt.value) if stmt.value is not None else None
        raise Return(value)

    def visit_var_stmt(self, stmt: Var):
        value = self._evaluate(stmt.initializer) if stmt.initializer is not None else None
        self.environment.define(stmt.name.lexeme, value)

    def visit_while_stmt(self, stmt: While):
        while self._is_truthy(self._evaluate(stmt.condition)):
            self._execute(stmt.body)