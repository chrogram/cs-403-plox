from .expr import Expr, Assign, Binary, Call, Get, Grouping, Literal, Logical, Set, Super, This, Unary, Variable, Visitor as ExprVisitor
from .stmt import Stmt, Block, Class, Expression, Function, If, Print, Return, Var, While, Visitor as StmtVisitor

class AstPrinter(ExprVisitor, StmtVisitor):
    def print(self, item):
        return item.accept(self)

    def _parenthesize(self, name, *exprs):
        parts = [f"({name}"]
        for expr in exprs:
            parts.append(" ")
            parts.append(expr.accept(self))
        parts.append(")")
        return "".join(parts)

    def visit_binary_expr(self, expr: Binary):
        return self._parenthesize(expr.operator.lexeme, expr.left, expr.right)

    def visit_grouping_expr(self, expr: Grouping):
        return self._parenthesize("group", expr.expression)

    def visit_literal_expr(self, expr: Literal):
        if expr.value is None: return "nil"
        return str(expr.value)

    def visit_unary_expr(self, expr: Unary):
        return self._parenthesize(expr.operator.lexeme, expr.right)
    
    # Add other visitor methods as needed for a complete printer
    def visit_assign_expr(self, expr: Assign):
        return self._parenthesize(f"assign {expr.name.lexeme}", expr.value)

    def visit_variable_expr(self, expr: Variable):
        return expr.name.lexeme
    
    # ... Implement other Stmt and Expr visitors if a full tree print is desired