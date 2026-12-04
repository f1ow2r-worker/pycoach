"""项目库：整段可运行的完整小程序，按「段」标注每段在干什么。

约定：一段的标题写成
    # ─── 1. 先约好规则 ───
紧跟其后的注释行，就是这一段的说明。
前端按这个规则切段，点哪段就跳哪段。
"""

from __future__ import annotations

PROJECTS: list[dict] = [
    {
        "id": "g1",
        "title": "石头剪刀布",
        "tagline": "随机 + 判断 + 函数 + 计数",
        "level": "入门",
        "teaches": ["random.randint", "字典", "if / elif", "def 函数", "while 循环", "计数器"],
        "file": "项目/01-石头剪刀布.py",
        "template": '''# 石头剪刀布 —— 和电脑对战，最后看比分
# 把鼠标放到任意一段上，右侧会告诉你这一段在干什么。

import random

# ─── 1. 先约好规则 ───
# 用数字代表手势：0 石头、1 剪刀、2 布。
# names 负责把数字翻译成人话，beats 写死「谁赢谁」：
# 石头(0)赢剪刀(1)，剪刀(1)赢布(2)，布(2)赢石头(0)。

names = ["石头", "剪刀", "布"]
beats = {0: 1, 1: 2, 2: 0}

# ─── 2. 打一局 ───
# 电脑从 0/1/2 里随机抽一个，然后比较：
# 一样是平，player 能赢 computer 就是玩家赢，否则电脑赢。
# 注意这个函数只负责「算结果」，不负责打印——这样它才能被重复使用。

def play_round(player):
    computer = random.randint(0, 2)

    if player == computer:
        return "平"
    if beats[player] == computer:
        return "你赢"
    return "电脑赢"

# ─── 3. 一直玩到你想停 ───
# while True 是个死循环，出口是用户直接回车（text == ""）时的 break。
# continue 表示这一轮作废，重新问一次。

wins, loses, draws = 0, 0, 0

while True:
    text = input("出拳（0 石头 / 1 剪刀 / 2 布，回车退出）：")

    if text == "":
        break
    if text not in ("0", "1", "2"):
        print("只能输入 0、1、2")
        continue

    player = int(text)
    computer = random.randint(0, 2)
    result = play_round(player)

    print(f"你出 {names[player]}，电脑出 {names[computer]} —— {result}")

    if result == "你赢":
        wins = wins + 1
    elif result == "电脑赢":
        loses = loses + 1
    else:
        draws = draws + 1

# ─── 4. 收尾：报比分 ───
# 循环结束后，把三个计数器拼成一句话。

print(f"\\n比分：赢 {wins}，输 {loses}，平 {draws}")
if wins > loses:
    print("今天你运气不错")
elif wins < loses:
    print("电脑今天手气更好")
else:
    print("平手")
''',
    },
    {
        "id": "g2",
        "title": "用字符画一棵树",
        "tagline": "for 循环 + 字符串乘法（纯视觉）",
        "level": "入门",
        "teaches": ["for 循环", "range", "字符串乘法", "空格对齐"],
        "file": "项目/02-画一棵树.py",
        "template": '''# 用字符画一棵树 —— 不需要任何第三方库，运行就能看到
# 核心只有一句话：每一行 = 若干个空格 + 若干个符号。

# ─── 1. 先看字符串乘法 ───
# Python 里 "=" * 5 就是 "====="，"-" * 3 就是 "---"。
# 比写 5 遍方便，也比循环快。

print("=" * 20)

# ─── 2. 一行一行往下画 ───
# 树的第 i 行：左边要 (高度 - i) 个空格，中间要 (2i - 1) 个符号。
# i 从 1 开始数，所以第一行是 1 个符号，第二行 3 个，第三行 5 个。

height = 8

for i in range(1, height + 1):
    spaces = " " * (height - i)
    leaves = "*" * (2 * i - 1)
    print(spaces + leaves)

# ─── 3. 加上树干 ───
# 树干只要画两行，位置和树根对齐：前面留 (height - 2) 个空格。

for i in range(2):
    print(" " * (height - 2) + "|||")

# ─── 4. 换个字符，再画一条分隔线 ───

print("=" * 20)

for i in range(1, 6):
    print(" " * (6 - i) + "▲" * (2 * i - 1))

print("把 height 改成 12 再跑一次，看看树会不会变高")
''',
    },
    {
        "id": "g3",
        "title": "简易记账本",
        "tagline": "列表 + 字典 + 统计（结构化的数据）",
        "level": "进阶",
        "teaches": ["list", "dict", "列表套字典", "for 遍历", "求最大值", "f-string"],
        "file": "项目/03-简易记账.py",
        "template": '''# 简易记账本 —— 记几笔，然后算出总额和最贵的一笔
# 这是真实程序里最常见的结构：一个列表，里面每一格是一个字典。

# ─── 1. 准备一个空的账本 ───
# records 是列表，每一笔账是一个字典 {"名字": ..., "金额": ...}。
# 列表负责「顺序」，字典负责「字段」——两者配合就是一张表。

records = []

# ─── 2. 记一笔 ───
# 用函数封装，以后想加时间、分类，只改这一个地方。

def add(name, price):
    records.append({"名字": name, "金额": float(price)})

# ─── 3. 算总额和最贵的一笔 ───
# total 是累加器，必须初始化在循环外面，否则每转一圈就被清零。
# 找最大值用的是「先假设第一个最大，再逐个比」的老办法。

def summary():
    if not records:
        return 0, None

    total = 0
    for item in records:
        total = total + item["金额"]

    most = records[0]
    for item in records:
        if item["金额"] > most["金额"]:
            most = item

    return total, most

# ─── 4. 随便记几笔 ───
# 这里直接写好三条，省得每次都手输。想手动记账就改成 input()。

add("咖啡", 18)
add("午饭", 25.5)
add("地铁", 4)

# ─── 5. 打印账单 ───
# 用 f-string 把每一列对齐，看起来像一张真的表格。

print("名字      金额")
print("-" * 20)

for item in records:
    print(f"{item['名字']:<8}{item['金额']:>8.2f}")

total, most = summary()

print("-" * 20)
print(f"合计：{total:.2f} 元")
print(f"最贵的一笔：{most['名字']} {most['金额']:.2f} 元")
print(f"平均每笔：{total / len(records):.2f} 元")
''',
    },
    {
        "id": "g4",
        "title": "猜单词",
        "tagline": "随机 + 字符串切片 + 循环",
        "level": "进阶",
        "teaches": ["random.choice", "字符串切片", "len", "while", "提示信息"],
        "file": "项目/04-猜单词.py",
        "template": '''# 猜单词 —— 给你首字母和长度，猜三次
# 学三个东西：怎么从列表里随机拿一个、怎么切字符串、怎么给提示。

import random

# ─── 1. 准备词库 ───
# 一个普通的列表，random.choice 从中随机抽一个，比 randint + 下标更省事。

words = ["python", "computer", "banana", "school", "orange", "garden"]

# ─── 2. 把单词藏起来 ───
# answer[:2] 是「前两个字符」，"*" * n 是重复 n 次。
# 所以 hint 长这样：py****

answer = random.choice(words)
hint = answer[:2] + "*" * (len(answer) - 2)

print("猜一个英文单词")
print(f"提示：{hint}（一共 {len(answer)} 个字母）")

# ─── 3. 给三次机会 ───
# 用 for 循环固定次数，比 while + 计数器短。
# guess.strip() 去掉用户不小心打进去的空格，lower() 统一成小写。

for i in range(3):
    guess = input(f"第 {i + 1} 次，你猜是：").strip().lower()

    if guess == answer:
        print("猜对了！")
        break
    elif len(guess) != len(answer):
        print(f"长度不对，答案是 {len(answer)} 个字母")
    elif guess[:2] != answer[:2]:
        print("开头两个字不对")
    else:
        print("开头对了，后面再想想")

# ─── 4. 不管猜没猜中，最后都公布答案 ───
# 这段在 for 外面，所以一定会执行到。

print(f"答案是：{answer}")
''',
    },
    {
        "id": "g5",
        "title": "密码生成器",
        "tagline": "字符串 + 随机 + 循环拼接（真能用）",
        "level": "入门",
        "teaches": ["string 模块", "random.choice", "for 循环拼接", "input + int", "条件判断"],
        "file": "项目/05-密码生成器.py",
        "template": '''# 密码生成器 —— 生成长度你自己定的随机密码
# 这个程序小，但是「真的能用」，可以改一改收藏起来。

import random
import string

# ─── 1. 准备可选字符 ───
# string 是 Python 自带的模块，装好了各种字符集合，不用自己敲 a-z。
# 三个集合拼起来，就是「字母 + 数字 + 几个符号」。

letters = string.ascii_letters      # a-z 和 A-Z
digits = string.digits              # 0-9
symbols = "!@#$%&*"
pool = letters + digits + symbols

# ─── 2. 问长度 ───
# 用户可能输个 0 或者输个字母，这里做个最基本的兜底。

text = input("想要几位密码（8-32）：")

if not text.isdigit():
    print("要输入数字哦，先按 12 位给你生成")
    length = 12
else:
    length = int(text)
    if length < 8:
        print("太短了，最少 8 位，按 8 位生成")
        length = 8
    elif length > 32:
        print("太长了，按 32 位生成")
        length = 32

# ─── 3. 一位一位抽出来拼起来 ───
# 从空字符串开始，每转一圈抽一个字符接在后面。
# random.choice(pool) 就是从 pool 里随机拿一个字符。

password = ""
for i in range(length):
    password = password + random.choice(pool)

# ─── 4. 输出，顺便给个强度提示 ───

print(f"\\n你的密码：{password}")
print(f"长度 {length} 位")

has_digit = False
for ch in password:
    if ch in digits:
        has_digit = True

if length >= 12 and has_digit:
    print("强度：还不错")
else:
    print("强度：一般，建议 12 位以上并包含数字")
''',
    },
]
