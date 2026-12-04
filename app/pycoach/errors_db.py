"""错误模式库：把 Python 的报错翻译成人话。

每条规则是 (异常类型, 消息正则, 标题, 解释, 改法)。
异常类型写 "*" 表示不限类型。
字符串里的 {msg} 会被替换成原始报错消息。
"""

from __future__ import annotations

import re
from typing import NamedTuple


class Rule(NamedTuple):
    exc: str
    pattern: str
    title: str
    detail: str
    fix: str


RULES: list[Rule] = [
    # ---------- 语法 / 缩进 ----------
    Rule("SyntaxError", r"expected ':'",
         "这行末尾少了一个冒号",
         "if / for / while / def / class 这类语句的结尾必须是英文冒号 `:`，而且不能用中文的「：」。",
         "在这行最后补一个英文冒号 `:`"),
    Rule("SyntaxError", r"invalid syntax",
         "这一行的写法 Python 读不懂",
         "最常见的原因有三种：中文标点、少了冒号、括号没配对。",
         "对照下面标出的这一行，逐个检查符号"),
    Rule("SyntaxError", r"was never closed|unexpected EOF",
         "括号没有关上",
         "左边有几个 `(` `[` `{`，右边就得有同样多的 `)` `]` `}`。",
         "数一数这一行的括号，把没关的补上"),
    Rule("SyntaxError", r"unmatched '\)'|unmatched '\]'",
         "多了一个右括号",
         "右边的 `)` 或 `]` 比左边的多，通常是复制粘贴留下的。",
         "把这行多余的右括号删掉"),
    Rule("IndentationError", r"unexpected indent",
         "这一行多缩进了",
         "Python 用缩进表示「属于上一行」，这一行的缩进比上一行多，但上一行并不是 if / for / def 这类需要缩进的语句。",
         "把这一行左边的空格删掉，和上一行对齐"),
    Rule("IndentationError", r"expected an indented block",
         "上一行后面应该缩进",
         "if / for / while / def 的下一行必须往右缩进 4 个空格，表示「这些是要执行的」。",
         "在下一行开头按 4 个空格（或一个 Tab）"),
    Rule("TabError", r".*",
         "空格和 Tab 混着用了",
         "Python 对缩进极其严格，同一段代码里混用空格和 Tab 会直接报错，而且肉眼看不出区别。",
         "把这一行的缩进全部删掉，重新用 4 个空格"),
    Rule("SyntaxError", r"cannot assign to",
         "等号左边不是能赋值的东西",
         "`=` 左边必须是一个变量名，不能是 `1 = x` 这种。",
         "把变量名放到等号左边"),

    # ---------- 名字 / 变量 ----------
    Rule("NameError", r"name '(?P<name>[^']+)' is not defined",
         "用了一个还没定义的名字",
         "Python 不认识 `{name}`：要么是拼写错了，要么还没给它赋值就用了。",
         "检查拼写；如果是第一次用，先写一行 `{name} = 值`"),
    Rule("UnboundLocalError", r"local variable '(?P<name>[^']+)' referenced before assignment",
         "函数里的变量还没赋值就用了",
         "函数内部对这个变量赋值，Python 就认为它是局部变量；在任何赋值之前读它就会报这个错。",
         "先给 `{name}` 赋一个初始值，或者在函数开头写 `global`"),

    # ---------- 类型 ----------
    Rule("TypeError", r"unsupported operand type\(s\) for \+: '(\w+)' and '(\w+)'",
         "两种东西不能相加",
         "`+` 要么加两个数字，要么拼两段文字，不能把「文字」和「数字」加在一起。",
         "把文字转成数字 `int(x)` / `float(x)`，或者用 f-string 拼起来：`f\"{a}{b}\"`"),
    Rule("TypeError", r"can only concatenate str",
         "文字只能和文字拼",
         "`\"你好\" + 18` 是不行的，Python 不会自动帮你把数字变成文字。",
         "用 f-string：`f\"你好 {age}\"`，或者 `str(age)`"),
    Rule("TypeError", r"not supported between instances of '(\w+)' and '(\w+)'",
         "这两种东西不能比大小",
         "从 `input()` 拿到的是**文字**，不能直接和数字比大小或比相等。",
         "先转换：`guess = int(input(\"...\"))`"),
    Rule("TypeError", r"'(\w+)' object is not iterable",
         "这个东西不能被 for 遍历",
         "数字不能一个个取出来，能遍历的通常是列表、字符串、字典、range。",
         "想要 1 到 10，用 `for i in range(1, 11):`"),
    Rule("TypeError", r"'(\w+)' object is not subscriptable",
         "不能对它用方括号取值",
         "`x[0]` 只能用在列表、字符串、字典这类东西上，不能用在数字上。",
         "确认 `x` 到底是什么类型，可以先 `print(type(x))` 看一眼"),
    Rule("TypeError", r"'(\w+)' object is not callable",
         "把变量当成函数用了",
         "在名字后面加括号表示「调用函数」，但这个名字其实是一个值，不是函数。",
         "检查是不是给函数名重新赋值了，或者多写了一对括号"),
    Rule("TypeError", r"'NoneType' object is (not subscriptable|not iterable|not callable|has no attribute)",
         "函数忘了 return",
         "函数没有写 `return` 时，默认返回 `None`（什么都没有）。你拿到 `None` 再去用它，就会报这个错。",
         "在函数最后加一行 `return 结果`"),
    Rule("TypeError", r"missing 1 required positional argument",
         "调用函数时少给了一个参数",
         "函数定义时要求几个参数，调用时就得给几个。",
         "对照函数定义，把漏掉的参数补上"),

    # ---------- 取值 ----------
    Rule("IndexError", r"list index out of range",
         "下标超出范围了",
         "列表只有 3 个元素，下标就是 0、1、2；写 `[3]` 就越界了。",
         "最大下标是「长度 - 1」，可以用 `len(x) - 1`，或者用 `x[-1]` 取最后一个"),
    Rule("KeyError", r"'(?P<key>[^']+)'",
         "字典里没有这个键",
         "字典取值 `d[\"xxx\"]` 时，键必须真的存在，否则直接报错。",
         "用 `d.get(\"xxx\")` 取，取不到会返回 `None`，不会报错"),
    Rule("ZeroDivisionError", r".*",
         "除以 0 了",
         "数学上除数不能是 0，Python 也一样。",
         "在除之前先判断 `if b != 0:`，或者给一个默认值"),
    Rule("ValueError", r"invalid literal for int\(\) with base 10: '(?P<text>[^']*)'",
         "int() 里的东西不是数字",
         "`int(\"abc\")` 转不了。`input()` 拿到的是文字，用户如果输入了字母，转换就会失败。",
         "用 `try/except` 包住，或者先用 `.isdigit()` 判断一下"),
    Rule("ValueError", r"unpacked|too many values",
         "左边变量的个数和右边对不上",
         "`a, b = [1,2,3]` 这种，左右数量必须一致。",
         "数一下两边各是几个，多的用 `_` 接或者只取需要的部分"),

    # ---------- 输入输出 / 文件 ----------
    Rule("EOFError", r".*",
         "程序在等输入，但没有东西可输",
         "运行到 `input()` 时它在等键盘输入，但这次运行没有提供输入内容。",
         "在下方「输入」框里填上要喂给程序的内容（每行一个），再运行"),
    Rule("ModuleNotFoundError", r"No module named '(?P<name>[^']+)'",
         "找不到这个模块",
         "`import {name}` 里的名字拼错了，或者这个库还没装。",
         "检查拼写；如果是第三方库，需要先安装"),
    Rule("FileNotFoundError", r"\[Errno 2\].*'(?P<path>[^']+)'",
         "找不到这个文件",
         "程序要打开的文件不在它以为的位置。注意：程序运行时的当前目录，就是脚本所在的文件夹。",
         "把文件放到脚本同一个文件夹里，或者写完整的绝对路径"),
    Rule("PermissionError", r".*",
         "没有权限操作这个文件",
         "文件可能正被别的程序占用（比如 Excel 开着），或者这是个只读位置。",
         "关掉占用它的程序再试"),

    # ---------- 其他 ----------
    Rule("AttributeError", r"'(\w+)' object has no attribute '(?P<attr>[^']+)'",
         "这个东西没有 {attr} 这个功能",
         "可能是把列表的方法用在了字符串上，或者方法名拼错了（`append` / `apend`）。",
         "检查拼写；`print(type(x))` 看看它到底是什么类型"),
    Rule("RecursionError", r".*",
         "递归没有尽头",
         "函数自己调用自己没有停下来的条件，一路往下直到撑爆。",
         "检查递归函数里有没有 `if` 让它在某个条件下不再调用自己"),
    Rule("MemoryError", r".*",
         "内存被用光了",
         "通常是死循环里不停往列表里塞东西。",
         "检查循环有没有退出条件"),
]


def match_rule(exc_type: str, message: str, line_text: str = "") -> Rule | None:
    for rule in RULES:
        if rule.exc != "*" and rule.exc != exc_type:
            continue
        pattern = re.compile(rule.pattern)
        m = pattern.search(message or "")
        if m:
            return rule
    return None
