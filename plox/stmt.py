from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List
from .token_class import Token
from . import expr as Expr

class Visitor(ABC):
    @abstractmethod
    def visit_block_stmt(self, stmt): pass
    @abstractmethod
    def visit_class_stmt(self, stmt): pass
    @abstractmethod
    def visit_expression_stmt(self, stmt): pass
    @abstractmethod
    def visit_function_stmt(self, stmt): pass
    @abstractmethod
    def visit_if_stmt(self, stmt): pass
    @abstractmethod
    def visit_print_stmt(self, stmt): pass
    @abstractmethod
    def visit_return_stmt(self, stmt): pass
    @abstractmethod
    def visit_var_stmt(self, stmt): pass
    @abstractmethod
    def visit_while_stmt(self, stmt): pass

class Stmt(ABC):
    @abstractmethod
    def accept(self, visitor: Visitor): pass

@dataclass
class Block(Stmt):
    statements: List[Stmt]
    def accept(self, visitor: Visitor): return visitor.visit_block_stmt(self)

@dataclass
class Class(Stmt):
    name: Token
    superclass: Expr.Variable
    methods: List['Function']
    def accept(self, visitor: Visitor): return visitor.visit_class_stmt(self)

@dataclass
class Expression(Stmt):
    expression: Expr.Expr
    def accept(self, visitor: Visitor): return visitor.visit_expression_stmt(self)

@dataclass
class Function(Stmt):
    name: Token
    params: List[Token]
    body: List[Stmt]
    def accept(self, visitor: Visitor): return visitor.visit_function_stmt(self)

@dataclass
class If(Stmt):
    condition: Expr.Expr
    then_branch: Stmt
    else_branch: Stmt
    def accept(self, visitor: Visitor): return visitor.visit_if_stmt(self)

@dataclass
class Print(Stmt):
    expression: Expr.Expr
    def accept(self, visitor: Visitor): return visitor.visit_print_stmt(self)

@dataclass
class Return(Stmt):
    keyword: Token
    value: Expr.Expr
    def accept(self, visitor: Visitor): return visitor.visit_return_stmt(self)

@dataclass
class Var(Stmt):
    name: Token
    initializer: Expr.Expr
    def accept(self, visitor: Visitor): return visitor.visit_var_stmt(self)

@dataclass
class While(Stmt):
    condition: Expr.Expr
    body: Stmt
    def accept(self, visitor: Visitor): return visitor.visit_while_stmt(self)