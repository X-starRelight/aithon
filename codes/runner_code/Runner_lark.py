from lark import Lark, Transformer, Visitor, Token, Tree
from lark.visitors import v_args, Interpreter
import os
import pathlib
from copy import deepcopy
from typing import Any
import shutil
import objprint

folder = pathlib.Path(__file__).parent.parent.resolve()

with open(os.path.join(folder, 'TextFIles/Edition_logs/Chinese/Edition_logsForaithon.txt'), 'r', encoding='UTF-8') as f:
    Chinese_Edition_logsForaithon: str = f.read()

with open(os.path.join(folder, 'TextFIles/Edition_logs/Chinese/Edition_logsForEditor.txt'), 'r', encoding='UTF-8') as f:
    Chinese_Edition_logsForEditor: str = f.read()

def GetVersionForaithon():
    version = ''
    for _ in Chinese_Edition_logsForaithon.split('\n'):
        if _.endswith(' 版本：'):
            version: str = _[:-4]
        elif _.endswith(' 版本：\r'):
            version: str = _[:-5]
    return version

version = GetVersionForaithon()

with open(os.path.join(folder, './runner_code/KernelName'), 'r') as f:
    KernelName = f.read()

with open(os.path.join(folder, './runner_code/KernelVersion'), 'r') as f:
    KernelVersion = f.read()

# 定义aithon语法
aithon_grammar = r"""

    %import common.WS
    %import common.NEWLINE -> _NEWLINE
    %ignore WS

    %declare _INDENT _DEDENT

    start: statement*

    ?statement: assignment
              | function_definition
              | if_statement
              | while_statement
              | python_placeholder   // ← 新增这一行
              | expression_stmt
              | delete_stmt
              | import_stmt
              | comment
              | empty_line

    assignment: IDENTIFIER "=" expr
    delete_stmt: "del" IDENTIFIER
    import_stmt: "import" IDENTIFIER
    comment: /#[^\n]*/
    empty_line: _NEWLINE

    function_definition: "def_func" IDENTIFIER param_list ":" _NEWLINE statement_block
    param_list: "{" (IDENTIFIER ("," IDENTIFIER)*)? "}"

    if_statement: "if" "{" expr "}" ":" _NEWLINE statement_block
    while_statement: "while" "{" expr "}" ":" _NEWLINE statement_block

    statement_block: (_INDENT statement+ _DEDENT) | statement

    // 新增：处理 Python 占位符
    python_placeholder: PYTHON_PLACEHOLDER

    expression_stmt: expr

    ?expr: logic_or
    logic_or: logic_and ("or" logic_and)*
    logic_and: logic_not ("and" logic_not)*
    logic_not: "not" logic_not | comparison

    comparison: arith_expr (COMPARISON_OPERATOR arith_expr)*
    arith_expr: term ((ADD_OPERATOR) term)*
    term: factor ((MUL_OPERATOR) factor)*
    factor: unary
    unary: SIGN? primary

    primary: primary_element (attribute_access_suffix | function_call_suffix)*
    primary_element: IDENTIFIER | "(" expr ")" | STRING | NUMBER
    attribute_access_suffix: "." IDENTIFIER
    function_call_suffix: "(" argument_list? ")"

    argument_list: argument ("," argument)*
    argument: expr | (IDENTIFIER "=" expr)

    COMPARISON_OPERATOR: "==" | "!=" | "<=" | ">=" | "<" | ">"
    ADD_OPERATOR: "+" | "-"
    MUL_OPERATOR: "*" | "/" | "//" | "%"
    SIGN: "-"

    IDENTIFIER: /[a-zA-Z_][a-zA-Z0-9_]*/
    STRING: /"[^"]*"|'[^']*'/
    NUMBER: /-?\d+(\.\d+)?/
    PYTHON_PLACEHOLDER: /__PYTHON_BLOCK_\d+__/   // ← 新增这一行

"""

import re

def preprocess_aithon(code: str):
    """预处理，只匹配顶层的 python 块（简单实现）"""
    blocks = []
    placeholder_index = 0
    
    def replace_func(match):
        nonlocal placeholder_index
        full_match = match.group(0)
        indent = match.group(1)
        keyword = match.group(2)
        params = match.group(3)
        body = match.group(4)
        
        placeholder = f"__PYTHON_BLOCK_{placeholder_index}__"
        blocks.append((keyword, params, body))
        placeholder_index += 1
        return f"{indent}{placeholder}\n"
    
    # 匹配：任意缩进 + python/__OP__ + 参数 + : + 缩进块
    pattern = r'^([ \t]*)(python|__OP__)\s*(\{[^}]*\})\s*:\s*\n((?:\1[^\n]*\n?)+?)(?=\n(?:\1[^\t ]|[^\t ])|\Z)'
    processed = re.sub(pattern, replace_func, code, flags=re.MULTILINE | re.DOTALL)
    
    return processed, blocks

class Object:
    def __init__(self, value: object):
        self.value = value
    
    def __add__(self, other):
        if hasattr(other, 'value'):
            return Object(self.value + other.value)
        return Object(self.value + other)

    def __mul__(self, other):
        if hasattr(other, 'value'):
            return Object(self.value * other.value)
        return Object(self.value * other)
    
    def __sub__(self, other):
        if hasattr(other, 'value'):
            return Object(self.value - other.value)
        return Object(self.value - other)
        
    def __truediv__(self, other):
        if hasattr(other, 'value'):
            return Object(self.value / other.value)
        return Object(self.value / other)
    
    def __repr__(self) -> str:
        return f'<{self.__class__.__name__} [{self.value}] {id(self)}>'

class Str(Object):
    def __init__(self, value: object):
        self.value = str(value)
    
    def __add__(self, other):
        if hasattr(other, 'value'):
            return Str(self.value + other.value)
        return Str(self.value + str(other))

    def __mul__(self, other):
        if hasattr(other, 'value'):
            return Str(self.value * other.value)
        return Str(self.value * int(other))
    
    def __repr__(self) -> str:
        return f'<Object.{self.__class__.__name__} [\'{self.value}\'] {id(self)}>'

class Int(Object):
    def __init__(self, value: object):
        self.value = int(value)
    
    def __add__(self, other):
        if hasattr(other, 'value'):
            return Int(self.value + other.value)
        return Int(self.value + int(other))

    def __mul__(self, other):
        if hasattr(other, 'value'):
            return Int(self.value * other.value)
        return Int(self.value * int(other))
        
    def __sub__(self, other):
        if hasattr(other, 'value'):
            return Int(self.value - other.value)
        return Int(self.value - int(other))
        
    def __truediv__(self, other):
        if hasattr(other, 'value'):
            if isinstance(other, Int):
                return Int(self.value // other.value)  # 整数除法
            return Float(self.value / other.value)  # 浮点除法
        return Float(self.value / int(other))
    
    def __repr__(self) -> str:
        return f'<Object.{self.__class__.__name__} [{self.value}] {id(self)}>'

class Float(Object):
    def __init__(self, value: object):
        self.value = float(value)
    
    def __add__(self, other):
        if hasattr(other, 'value'):
            return Float(self.value + other.value)
        return Float(self.value + float(other))

    def __mul__(self, other):
        if hasattr(other, 'value'):
            return Float(self.value * other.value)
        return Float(self.value * float(other))
        
    def __sub__(self, other):
        if hasattr(other, 'value'):
            return Float(self.value - other.value)
        return Float(self.value - float(other))
        
    def __truediv__(self, other):
        if hasattr(other, 'value'):
            return Float(self.value / other.value)
        return Float(self.value / float(other))
    
    def __repr__(self) -> str:
        return f'<Object.{self.__class__.__name__} [{self.value}] {id(self)}>'


class AithonParser:
    def __init__(self):
        self.parser = Lark(aithon_grammar, parser='lalr', lexer='contextual', debug=True)
    
    def parse(self, code: str):
        """
        解析给定的 Aithon 代码
        
        Args:
            code (str): 要解析的 Aithon 代码字符串
            
        Returns:
            Tree: Lark 解析树
        """
        if not code.endswith('\n'):
            code += '\n'
        return self.parser.parse(code)

# 使用示例
def create_parser():
    """
    创建并返回 Aithon 解析器实例
    """
    return AithonParser()

from typing import Any
from lark import Transformer

# 定义AST节点类
class ASTNode:
    """AST节点基类"""
    pass

class Program(ASTNode):
    """程序节点"""
    def __init__(self, body: list[
        'FunctionDefinition | \
        PythonBlock | \
        IfStatement | \
        WhileStatement | \
        WithStatement | \
        ExpressionStatement | \
        Assignment | \
        DeleteStatement | \
        ImportStatement | \
        Comment | \
        EmptyLine'
    ]):
        self.body: list[
            'FunctionDefinition | \
            PythonBlock | \
            IfStatement | \
            WhileStatement | \
            WithStatement | \
            ExpressionStatement | \
            Assignment | \
            DeleteStatement | \
            ImportStatement | \
            Comment | \
            EmptyLine'
        ] = body

class FunctionDefinition(ASTNode):
    """函数定义节点"""
    def __init__(self, name: str, params: list[str], body: list[
        'FunctionDefinition | \
        PythonBlock | \
        IfStatement | \
        WhileStatement | \
        WithStatement | \
        ExpressionStatement | \
        Assignment | \
        DeleteStatement | \
        ImportStatement | \
        Comment | \
        EmptyLine'
    ]):
        self.name = name
        self.params = params
        self.body = body

class PythonBlock(ASTNode):
    """Python代码块节点"""
    def __init__(self, params: list[str], body: str):
        self.params = params
        self.body = body

class IfStatement(ASTNode):
    """if语句节点"""
    def __init__(self, condition: ASTNode, body: list[
        'FunctionDefinition | \
        PythonBlock | \
        IfStatement | \
        WhileStatement | \
        WithStatement | \
        ExpressionStatement | \
        Assignment | \
        DeleteStatement | \
        ImportStatement | \
        Comment | \
        EmptyLine'
    ]):
        self.condition = condition
        self.body = body

class WhileStatement(ASTNode):
    """while语句节点"""
    def __init__(self, condition: ASTNode, body: list[
        'FunctionDefinition | \
        PythonBlock | \
        IfStatement | \
        WhileStatement | \
        WithStatement | \
        ExpressionStatement | \
        Assignment | \
        DeleteStatement | \
        ImportStatement | \
        Comment | \
        EmptyLine'
    ]):
        self.condition = condition
        self.body = body

class WithStatement(ASTNode):
    """with语句节点"""
    def __init__(self, with_item: ASTNode, body: list[
        'FunctionDefinition | \
        PythonBlock | \
        IfStatement | \
        WhileStatement | \
        WithStatement | \
        ExpressionStatement | \
        Assignment | \
        DeleteStatement | \
        ImportStatement | \
        Comment | \
        EmptyLine'
    ]):
        self.with_item = with_item
        self.body = body

class WithItemAs(ASTNode):
    """with语句as子句节点"""
    def __init__(self, expr: ASTNode, alias: str):
        self.expr = expr
        self.alias = alias

class ExpressionStatement(ASTNode):
    """表达式语句节点"""
    def __init__(self, expression: ASTNode):
        self.expression = expression

class Assignment(ASTNode):
    """赋值语句节点"""
    def __init__(self, variable: str, value: ASTNode):
        self.variable = variable
        self.value = value

class DeleteStatement(ASTNode):
    """删除语句节点"""
    def __init__(self, variable: str):
        self.variable = variable

class ImportStatement(ASTNode):
    """导入语句节点"""
    def __init__(self, module: str):
        self.module = module

class Comment(ASTNode):
    """注释节点"""
    def __init__(self, content: str):
        self.content = content

class EmptyLine(ASTNode):
    """空行节点"""
    pass

class BinaryOperation(ASTNode):
    """二元操作节点"""
    def __init__(self, operator: str, left: ASTNode, right: ASTNode):
        self.operator = operator
        self.left = left
        self.right = right

class UnaryOperation(ASTNode):
    """一元操作节点"""
    def __init__(self, operator: str, operand: ASTNode):
        self.operator = operator
        self.operand = operand

class AttributeAccess(ASTNode):
    """属性访问节点"""
    def __init__(self, object: ASTNode, attribute: str):
        self.object = object
        self.attribute = attribute

class FunctionCall(ASTNode):
    """函数调用节点"""
    def __init__(self, function: ASTNode, arguments: list[
        'FunctionDefinition | \
        PythonBlock | \
        IfStatement | \
        WhileStatement | \
        WithStatement | \
        ExpressionStatement | \
        Assignment | \
        DeleteStatement | \
        ImportStatement | \
        Comment | \
        EmptyLine'
    ]):
        self.function = function
        self.arguments = arguments

class KeywordArgument(ASTNode):
    """关键字参数节点"""
    def __init__(self, name: str, value: ASTNode):
        self.name = name
        self.value = value

class Identifier(ASTNode):
    """标识符节点"""
    def __init__(self, name: str):
        self.name = name

class StringLiteral(ASTNode):
    """字符串字面量节点"""
    def __init__(self, value: str):
        self.value = value

class NumberLiteral(ASTNode):
    """数字字面量节点"""
    def __init__(self, value: int | float):
        self.value = value

class UnknownNode(ASTNode):
    """未知节点"""
    def __init__(self, value: Any):
        self.value = value

# 字节码转换器类
class AithonToBytecode(Transformer):
    """
    将Aithon语法树转换为基于类的AST节点表示
    """
    def __init__(self, blocks=None):
        super().__init__()
        self.blocks = blocks or []
        self.functions = {}
        self.variables = {}
    
    def transform(self, tree: Tree[Any]) -> Program:
        return super().transform(tree)

    def start(self, items: list[Any]) -> Program:
        filtered_items = [item for item in items if item is not None]
        return Program(filtered_items)
    
    def statement(self, items: list[Any]) -> ASTNode:
        return items[0] if items else None
    
    def function_definition(self, items: list[Any]) -> FunctionDefinition:
        name = items[0]
        params = items[1] if len(items) > 1 else []
        body_items = items[6] if len(items) > 6 else []
        body = body_items if isinstance(body_items, list) else [body_items]
        
        func_def = FunctionDefinition(name, params, body)
        self.functions[name.name] = func_def
        return func_def

    def if_statement(self, items: list[Any]) -> IfStatement:
        condition = items[0]
        body_items = items[5] if len(items) > 5 else []
        body = body_items if isinstance(body_items, list) else [body_items]
        return IfStatement(condition, body)

    def while_statement(self, items: list[Any]) -> WhileStatement:
        condition = items[0]
        body_items = items[7] if len(items) > 7 else []
        body = body_items if isinstance(body_items, list) else [body_items]
        return WhileStatement(condition, body)
    
    def param_list(self, items: list[Any]) -> list[Any]:
        return [item for item in items if item is not None]

    # 新增：处理 Python 占位符
    def python_placeholder(self, items: list[Any]) -> PythonBlock:
        token = items[0]  # Token('PYTHON_PLACEHOLDER', '__PYTHON_BLOCK_3__')
        print(token, items)
        placeholder = str(token)
        try:
            index = int(placeholder.split('_')[-1].rstrip('__'))
            if index < len(self.blocks):
                keyword, params_str, body = self.blocks[index]
                # 解析参数列表，例如 "{code, args}" -> ['code', 'args']
                if params_str.strip() == "{}":
                    params = []
                else:
                    inner = params_str[1:-1].strip()  # 去掉大括号
                    params = [p.strip() for p in inner.split(",")] if inner else []
                return PythonBlock(params, body)
            else:
                return PythonBlock([], "")
        except (ValueError, IndexError):
            return PythonBlock([], "")

    def statement_block(self, items):
        if len(items) >= 3:
            return items[2]
        return []
    
    def expression_stmt(self, items: list[Any]) -> ExpressionStatement:
        return ExpressionStatement(items[0])
    
    def assignment(self, items: list[Any]) -> Assignment:
        var_name = items[0]
        value = items[1]
        return Assignment(var_name, value)
    
    def delete_stmt(self, items: list[Any]) -> DeleteStatement:
        var_name = items[0]
        return DeleteStatement(var_name)
    
    def import_stmt(self, items: list[Any]) -> ImportStatement:
        module_name = items[0]
        return ImportStatement(module_name)
    
    def comment(self, items: list[Any]) -> Comment:
        content = str(items[0]) if items else ""
        if content.startswith('#'):
            content = content[1:]
        return Comment(content)
    
    def empty_line(self, items: list[Any]) -> EmptyLine:
        return EmptyLine()
    
    def IDENTIFIER(self, token: Token) -> Identifier:
        return Identifier(str(token))
    
    def STRING(self, token: Token) -> StringLiteral:
        return StringLiteral(str(token)[1:-1])
    
    def NUMBER(self, token: Token) -> NumberLiteral:
        num = float(token)
        if num.is_integer():
            return NumberLiteral(int(num))
        return NumberLiteral(num)
    
    def logic_or(self, items: list[Any]) -> ASTNode:
        if len(items) == 1:
            return items[0]
        result = items[0]
        for i in range(1, len(items), 2):
            operator = items[i]
            operand = items[i+1]
            result = BinaryOperation(operator, result, operand)
        return result
    
    def logic_and(self, items: list[Any]) -> ASTNode:
        if len(items) == 1:
            return items[0]
        result = items[0]
        for i in range(1, len(items), 2):
            operator = items[i]
            operand = items[i+1]
            result = BinaryOperation(operator, result, operand)
        return result
    
    def logic_not(self, items: list[Any]) -> ASTNode:
        if len(items) == 1:
            return items[0]
        expr = items[-1]
        for _ in items[:-1]:
            expr = UnaryOperation('not', expr)
        return expr
    
    def comparison(self, items: list[Any]) -> ASTNode:
        if len(items) == 1:
            return items[0]
        result = items[0]
        for i in range(1, len(items), 2):
            operator = items[i]
            operand = items[i+1]
            result = BinaryOperation(operator, result, operand)
        return result
    
    def arith_expr(self, items: list[Any]) -> ASTNode:
        if len(items) == 1:
            return items[0]
        result = items[0]
        for i in range(1, len(items), 2):
            operator = items[i]
            operand = items[i+1]
            result = BinaryOperation(operator, result, operand)
        return result
    
    def term(self, items: list[Any]) -> ASTNode:
        if len(items) == 1:
            return items[0]
        result = items[0]
        for i in range(1, len(items), 2):
            operator = items[i]
            operand = items[i+1]
            result = BinaryOperation(operator, result, operand)
        return result
    
    def factor(self, items: list[Any]) -> ASTNode:
        return items[0]
    
    def unary(self, items: list[Any]) -> ASTNode:
        if len(items) == 1:
            return items[0]
        sign = items[0]
        value = items[1]
        return UnaryOperation(sign, value)
    
    def primary(self, items: list[Any]) -> ASTNode:
        if len(items) == 1:
            return items[0]
        result = items[0]
        for item in items[1:]:
            if isinstance(item, tuple) and item[0] == 'attribute':
                result = AttributeAccess(result, item[1])
            elif isinstance(item, tuple) and item[0] == 'call':
                result = FunctionCall(result, item[1] if item[1] else [])
        return result
    
    def primary_element(self, items: list[Any]) -> ASTNode:
        return items[0]
    
    def attribute_access_suffix(self, items: list[Any]) -> tuple[str, Any]:
        return ('attribute', items[0])
    
    def function_call_suffix(self, items: list[Any]) -> tuple[str, Any]:
        if items:
            return ('call', items[0])
        return ('call', [])
    
    def argument_list(self, items: list[Any]) -> list[Any]:
        return items
    
    def argument(self, items: list[Any]) -> ASTNode:
        if len(items) == 1:
            return items[0]
        else:
            return KeywordArgument(items[0], items[2])

# Aithon代码执行器
class AithonExecutor:
    """Aithon代码执行器"""
    
    def __init__(self):
        self.globals = {}
        self.functions = {}
    
    def execute(self, program: Program):
        """执行整个程序"""
        for statement in program.body:
            self.execute_statement(statement)
    
    def execute_statement(self, statement: ASTNode):
        """执行单个语句"""
        if isinstance(statement, FunctionDefinition):
            self.functions[statement.name.name] = statement
        elif isinstance(statement, PythonBlock):
            self.execute_python_block(statement)
        elif isinstance(statement, ExpressionStatement):
            return self.execute_expression(statement.expression)
        elif isinstance(statement, Assignment):
            value = self.execute_expression(statement.value)
            self.globals[statement.variable.name] = value
        elif isinstance(statement, IfStatement):
            condition_result = self.execute_expression(statement.condition)
            if condition_result:
                for stmt in statement.body:
                    self.execute_statement(stmt)
        elif isinstance(statement, WhileStatement):
            while self.execute_expression(statement.condition):
                for stmt in statement.body:
                    self.execute_statement(stmt)
        elif isinstance(statement, FunctionCall):
            # 处理顶层函数调用语句
            self.execute_function_call(statement)
        elif isinstance(statement, EmptyLine):
            # 空行不处理
            pass
        # 其他语句类型分支
    
    def execute_expression(self, expression: ASTNode):
        """执行表达式"""
        if isinstance(expression, Identifier):
            return self.globals.get(expression.name)
        elif isinstance(expression, StringLiteral):
            return expression.value
        elif isinstance(expression, NumberLiteral):
            return expression.value
        elif isinstance(expression, FunctionCall):
            return self.execute_function_call(expression)
        # 其他表达式类型分支
        return None
    
    def execute_function_call(self, call: FunctionCall):
        """执行函数调用"""
        if isinstance(call.function, Identifier):
            func_name = call.function.name
            
            # 处理内置函数
            if func_name == 'print':
                args = [self.execute_expression(arg) for arg in call.arguments]
                print(*args)
                return None
            
            # 处理定义的函数
            if func_name in self.functions:
                func_def = self.functions[func_name]
                # 执行函数体中的所有语句
                result = None
                for statement in func_def.body:
                    # 如果execute_statement返回值，保存最后一个返回值
                    stmt_result = self.execute_statement(statement)
                    if stmt_result is not None:
                        result = stmt_result
                return result
        
        return None
    
    def execute_python_block(self, block: PythonBlock):
        """执行Python代码块"""
        # 创建局部命名空间
        local_namespace = self.globals.copy()
        
        try:
            # 执行Python代码
            exec(block.body, local_namespace)
            
            # 更新全局命名空间
            self.globals.update(local_namespace)
        except Exception as e:
            print(f"执行Python代码块时出错: {e}")

def main():
    code = '''\
def_func init{}:
    python {}:
        # 获取当前文件的父级目录的父级目录的父级目录的绝对路径
        base_path = pathlib.Path(__file__).parent.parent.parent.absolute()
        # 定义Python目录和7z压缩文件路径
        python_dir = base_path / './Python313Win'
        python_archive = base_path / './Python313Win.7z'
        # 如果Python目录不存在，则解压7z文件
        if not os.path.exists(python_dir):
            # 确保7z文件存在
            if os.path.exists(python_archive):
                # 创建目标目录
                # os.makedirs(python_dir, exist_ok=True)
                # 解压7z文件
                with py7zr.SevenZipFile(python_archive, mode='r') as archive:
                    archive.extractall(path=python_dir)
                    archive.extractall()
            else:
                raise FileNotFoundError(f"找不到压缩文件: {python_archive}")

def_func PythonCommand{command}:
    python {command}:
        import os, pathlib
        pythonpath = pathlib.Path(__file__).parent.parent.parent.absolute() / './Python313Win/python.exe'
        # print(f'{pythonpath} {command}')
        # print(os)
        os.system(f'{pythonpath} {command}')

def_func __Python__{code, args}:
    __OP__ {code, args}:
        import os, pathlib
        # pythonpath = pathlib.Path(__file__).parent.parent.absolute() / './Python313Win/python.exe'
        pythonpath = pathlib.Path(__file__).parent.parent.parent.absolute() / './Python313Win/python.exe'
        # tempFile = pathlib.Path(__file__).parent.absolute() / './temp/temp.py'
        tempFile = pathlib.Path(__file__).parent.parent.absolute() / './temp/temp.py'
        with open(tempFile, 'w') as f:
            f.write(code)
        os.system(f'{pythonpath} {tempFile}')
        while True:
            os.remove(tempFile)
            if not os.path.exists(tempFile):
                break

print('aaa')
python {}:
    print('hello world')

def_func a{}:
    print('hello worlda')

a()

'''

    code = '''\
def_func test{}:
    python {}:
        print("hello")

test()
'''

    # 预处理
    cleaned_code, blocks = preprocess_aithon(code)

    print("预处理后的代码:")
    print(cleaned_code)  # 👈 添加这行
    print("Blocks:", blocks)  # 👈 添加这行
    
    parser = create_parser()
    tree = parser.parse(cleaned_code)  # 注意：现在 parse 的是 cleaned_code

    # 使用 blocks 创建 transformer
    bytecode_transformer = AithonToBytecode(blocks=blocks)
    bytecode = bytecode_transformer.transform(tree)
    objprint.op(bytecode)

    executor = AithonExecutor()
    executor.execute(bytecode)

if __name__ == '__main__':
    main()