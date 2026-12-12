from lark import Lark, Transformer, Token, Tree
from lark.visitors import Interpreter
import copy

# 定义语法
grammar = """
NAME: /[a-zA-Z_][a-zA-Z0-9_]*/
NUMBER: /\\d+(\\.\\d+)?/
STRING: /"[^"\\\\]*(\\\\.[^"\\\\]*)*"/ | /'[^'\\\\]*(\\\\.[^'\\\\]*)*'/
WS: /[ \\t\\f\\r\\n]+/
%ignore WS

LPAREN: "("
RPAREN: ")"
LBRACE: "{"
RBRACE: "}"
COLON: ":"
EQUAL: "="
PLUS: "+"
MINUS: "-"
STAR: "*"
SLASH: "/"
POWER: "**"
COMMA: ","
DOT: "."

// 关键字
IF: "if"
ELIF: "elif"
ELSE: "else"
WHILE: "while"
DEF_FUNC: "def_func"
IMPORT: "import"
PRINT: "print"
DEL: "del"
END: "END"

?start: statements

statements: statement*

statement: def_func
         | if_statement
         | while_statement
         | import_statement
         | simple_statement
         | END

def_func: DEF_FUNC NAME LBRACE params RBRACE COLON block

params: [NAME ("," NAME)*]

if_statement: if_clause (elif_clause)* [else_clause]

if_clause: IF LBRACE expr RBRACE COLON block

elif_clause: ELIF LBRACE expr RBRACE COLON block

else_clause: ELSE COLON block

while_statement: WHILE LBRACE expr RBRACE COLON block

import_statement: IMPORT LPAREN NAME RPAREN

dotted_name: NAME (DOT NAME)*

block: statement+

simple_statement: NAME EQUAL expr
               | function_call
               | PRINT LPAREN [expr ("," expr)*] RPAREN
               | DEL NAME

function_call: NAME LPAREN [expr ("," expr)*] RPAREN

expr: atom
    | expr PLUS expr
    | expr MINUS expr
    | expr STAR expr
    | expr SLASH expr
    | expr POWER expr

atom: NUMBER
    | STRING
    | dotted_name
    | function_call
    | LPAREN expr RPAREN
    | NAME
"""

# 创建解析器
parser = Lark(grammar, parser='lalr')

# 读取文件内容
# with open("./test.ait", 'r') as file:
#     code = file.read()

code = """
a = "a"
b = "b"
c = 1 + 2 * (3 + 4)
d = 1 + 2 * (3 + 4)
e = 2 ** 3 + 1
f = 2 ** 3 + 1
g = 2.0 ** 3 + 1
h = print
i = print("Hello World")

def_func func{arg}:
    print(arg)

if {1}:
    print("1")
elif {2}:
    print("2")
else:
    print("3")

while {1}:
    print("1")
"""

# 解析代码
parsed_code = parser.parse(code)
print(parsed_code.pretty())

class Aithon(Interpreter):
    def __init__(self, environment_name="root"):
        super().__init__()
        self.variables = {}
        self.functions = {}
        self.environment_name = environment_name

    def start(self, tree):
        return self.visit_children(tree)

    def statements(self, tree):
        results = []
        for child in tree.children:
            result = self.visit(child)
            if result is not None:
                results.append(result)
        return results

    def statement(self, tree):
        if tree.children and hasattr(tree.children[0], 'type') and tree.children[0].type == "END":
            return "END"
        return self.visit_children(tree)[0]

    def simple_statement(self, tree):
        # 处理赋值语句: NAME EQUAL expr
        if len(tree.children) == 3 and hasattr(tree.children[1], 'type') and tree.children[1].type == "EQUAL":
            name = self.visit(tree.children[0])
            value = self.visit(tree.children[2])
            self.variables[name] = value
            return value
        # 处理删除语句: DEL NAME
        elif len(tree.children) == 2 and hasattr(tree.children[0], 'type') and tree.children[0].type == "DEL":
            name = self.visit(tree.children[1])
            if name in self.variables:
                del self.variables[name]
            return f"Deleted {name}"
        # 处理函数调用
        elif len(tree.children) >= 1:
            return self.visit(tree.children[0])
        return None

    def def_func(self, tree):
        # 函数定义: DEF_FUNC NAME LBRACE params RBRACE COLON block
        func_name = tree.children[1].value
        params = tree.children[3]  # params
        block = tree.children[5]   # block
        
        # 提取参数名
        param_names = []
        if hasattr(params, 'children'):
            for child in params.children:
                if hasattr(child, 'value'):
                    param_names.append(child.value)
        
        self.functions[func_name] = {
            'params': param_names,
            'block': block
        }
        return f"Function {func_name} defined with params {param_names}"

    def params(self, tree):
        return tree.children

    def if_statement(self, tree):
        # 处理完整的 if-elif-else 链
        for i, child in enumerate(tree.children):
            if child.data == "if_clause":
                condition = self.visit(child.children[1])  # expr
                if condition:
                    return self.visit(child.children[3])  # block
            elif child.data == "elif_clause":
                condition = self.visit(child.children[1])  # expr
                if condition:
                    return self.visit(child.children[3])  # block
            elif child.data == "else_clause":
                return self.visit(child.children[1])  # block
        return None

    def if_clause(self, tree):
        return self.visit_children(tree)

    def elif_clause(self, tree):
        return self.visit_children(tree)

    def else_clause(self, tree):
        return self.visit_children(tree)

    def while_statement(self, tree):
        # while 语句: WHILE LBRACE expr RBRACE COLON block
        condition_node = tree.children[1]
        block = tree.children[3]
        
        # 简化处理，只执行一次
        condition = self.visit(condition_node)
        if condition:
            return self.visit(block)
        return None

    def import_statement(self, tree):
        # 导入语句: IMPORT LPAREN NAME RPAREN
        module_name = tree.children[2].value
        # 简化的模块处理
        self.variables[module_name] = f"<module '{module_name}'>"
        return f"Imported {module_name}"

    def dotted_name(self, tree):
        # 处理点分名称
        names = [child.value for child in tree.children if hasattr(child, 'value')]
        return ".".join(names)

    def block(self, tree):
        # 代码块处理
        results = []
        for child in tree.children:
            result = self.visit(child)
            if result is not None and result != "END":
                results.append(result)
            elif result == "END":
                break
        return results

    def function_call(self, tree):
        # 函数调用: NAME LPAREN [expr ("," expr)*] RPAREN
        func_name = tree.children[0].value
        args = []
        
        # 收集参数
        for i in range(1, len(tree.children)):
            if not (hasattr(tree.children[i], 'type') and 
                   tree.children[i].type in ['LPAREN', 'RPAREN', 'COMMA']):
                args.append(self.visit(tree.children[i]))
        
        # 处理内置函数
        if func_name == 'print':
            if args:
                print(*args)
            else:
                print()
            return None
        
        # 处理自定义函数
        if func_name in self.functions:
            func_info = self.functions[func_name]
            # 保存当前变量环境
            old_vars = copy.deepcopy(self.variables)
            
            # 设置参数值
            param_names = func_info['params']
            for i, param_name in enumerate(param_names):
                if i < len(args):
                    self.variables[param_name] = args[i]
                else:
                    self.variables[param_name] = None
            
            # 执行函数体
            result = self.visit(func_info['block'])
            
            # 恢复变量环境
            self.variables = old_vars
            
            return result
        return None

    def expr(self, tree):
        # 表达式处理
        if len(tree.children) == 1:
            return self.visit(tree.children[0])
        elif len(tree.children) == 3:
            # 二元运算
            left = self.visit(tree.children[0])
            op = tree.children[1].value
            right = self.visit(tree.children[2])
            
            if op == '+':
                return left + right
            elif op == '-':
                return left - right
            elif op == '*':
                return left * right
            elif op == '/':
                return left / right
            elif op == '**':
                return left ** right
        elif len(tree.children) == 3 and hasattr(tree.children[0], 'type') and tree.children[0].type == 'LPAREN':
            # 括号表达式
            return self.visit(tree.children[1])

    def atom(self, tree):
        return self.visit_children(tree)[0]

    def NAME(self, token):
        # 变量名处理
        name = token.value
        if name in self.variables:
            return self.variables[name]
        return name

    def NUMBER(self, token):
        # 数字处理
        value = token.value
        if '.' in value:
            return float(value)
        else:
            return int(value)

    def STRING(self, token):
        # 字符串处理
        return token.value[1:-1]  # 去掉引号

# 使用示例
if __name__ == "__main__":
    # 解析代码
    tree = parser.parse(code)
    
    # 创建解释器并执行
    interpreter = Aithon()
    result = interpreter.visit(tree)
    
    # 打印变量状态
    print("\n变量状态:")
    for name, value in interpreter.variables.items():
        print(f"{name} = {value}")
    
    print("\n函数定义:")
    for name, func in interpreter.functions.items():
        print(f"{name}{func['params']}")