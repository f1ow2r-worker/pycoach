"""课程内容（教学模式）。

设计思路：
每个项目解决一件具体的事，语法在需要的时候才出现。
每个项目最后一步都是「小挑战」——把前面学的拼起来，给一个明确的目标。
"""

from __future__ import annotations

PROJECTS: list[dict] = [
    # ------------------------------------------------------------------ 1
    {
        "id": "p1",
        "title": "跟电脑说句话",
        "subtitle": "从第一行 print 开始",
        "why": "先把「我写一行字，电脑照做」这件事确认下来。这一步过了，后面的都不神秘。",
        "steps": [
            {
                "id": "p1s1",
                "title": "让它说一句话",
                "goal": "让屏幕上出现一句你自己写的话。",
                "hint": "print 后面括号里的内容，就是会显示出来的东西。",
                "file": "课程/01-跟电脑说句话/01-说句话.py",
                "template": '''# 这是你的第一条命令。
# 把引号里的字改成你想让电脑说的话，然后按 Ctrl+Enter 运行。

print("你好，我是 Python")
''',
            },
            {
                "id": "p1s2",
                "title": "把东西记在变量里",
                "goal": "用一个名字记住一个值，再把它打印出来。",
                "hint": "等号 = 的意思是「把右边的值放进左边的名字」，不是数学上的相等。",
                "file": "课程/01-跟电脑说句话/02-变量.py",
                "template": '''# 变量 = 给一个值起名字
# 起好名字以后，用名字就等于用那个值

name = "小明"
age = 12

print(name)
print(age)

# 值可以换掉，名字还是那个名字
name = "小红"
print(name)
''',
            },
            {
                "id": "p1s3",
                "title": "让它反过来问你",
                "goal": "让程序停下来等你输入，然后再回你一句话。",
                "hint": "input() 会等你打字。运行时在下方的「输入」框里填内容，再点运行。",
                "file": "课程/01-跟电脑说句话/03-问答.py",
                "template": '''# input() 会暂停程序，等你输入一行字，再把这行字交给你

name = input("你叫什么名字？")
print("你好，" + name)

# 关键：input() 拿到的永远是「文字」，哪怕你输入的是 18
''',
            },
            {
                "id": "p1s4",
                "title": "把文字拼得漂亮一点",
                "goal": "用 f-string 把变量嵌进一句话里。",
                "hint": 'f"..." 前面加个 f，里面用花括号 {变量名} 就能直接塞进去。',
                "file": "课程/01-跟电脑说句话/04-拼接.py",
                "template": '''# f-string：字符串前面加 f，用 {名字} 把变量塞进去
# 比用 + 拼接好用得多，而且数字也能直接放

name = input("你叫什么名字？")
age = input("你几岁了？")

print(f"你好，{name}！你今年 {age} 岁。")
print(f"明年你就 {int(age) + 1} 岁了。")
''',
            },
            {
                "id": "p1s5",
                "title": "小挑战：自我介绍卡片",
                "goal": "问三个问题，最后打印出一张对齐的小卡片。",
                "hint": "每一行 print 里的│只是普通字符，对齐得靠你自己数格子。",
                "file": "课程/01-跟电脑说句话/05-卡片.py",
                "template": '''# 把三个问题都问一遍，最后打印一张小卡片
# 试着把边框画得更整齐一点

name = input("名字：")
age = input("年龄：")
city = input("城市：")

print("---------------------")
print(f"  姓名：{name}")
print(f"  年龄：{age}")
print(f"  城市：{city}")
print("---------------------")
''',
            },
        ],
    },
    # ------------------------------------------------------------------ 2
    {
        "id": "p2",
        "title": "算算看",
        "subtitle": "数字、类型转换、算出一个结果",
        "why": "编程里最常见的活就是「拿数据、算一算、给结果」。这里把数字和文字分清。",
        "steps": [
            {
                "id": "p2s1",
                "title": "四则运算",
                "goal": "让 Python 帮你算数，看看除法有什么特别。",
                "hint": "/ 的结果永远带小数，哪怕刚好除得尽。",
                "file": "课程/02-算算看/01-运算.py",
                "template": '''a = 17
b = 5

print(a + b)
print(a - b)
print(a * b)
print(a / b)     # 结果带小数点
print(2 ** 10)   # 乘方：2 的 10 次方
''',
            },
            {
                "id": "p2s2",
                "title": "整除和余数",
                "goal": "用 // 和 % 回答「够不够分」和「剩几个」。",
                "hint": "// 是要几份，% 是还剩几个。100 块分给 7 个人，各 14 块，剩 2 块。",
                "file": "课程/02-算算看/02-整除.py",
                "template": '''money = 100
people = 7

each = money // people    # 每人分到几块
left = money % people     # 还剩几块

print(f"每人 {each} 块，还剩 {left} 块")

# 判断奇偶：除以 2 的余数是 0 就是偶数
n = 7
print(n % 2)
''',
            },
            {
                "id": "p2s3",
                "title": "文字要变成数字才能算",
                "goal": "把 input() 拿到的文字转成数字，再相加减。",
                "hint": "不转换的话，加法会把两段文字拼起来：\"12\" + \"3\" 得到 \"123\"。",
                "file": "课程/02-算算看/03-转换.py",
                "template": '''# input() 拿到的是文字，直接加会拼起来
x = input("第一个数：")
y = input("第二个数：")

print(x + y)          # 你会看到 12 和 3 拼成了 123

# 转成数字再算
print(int(x) + int(y))

# 有小数就用 float
print(float(x) + float(y))
''',
            },
            {
                "id": "p2s4",
                "title": "小挑战：打折计算器",
                "goal": "输入原价和折扣，算出实付金额，保留两位小数。",
                "hint": "打个八折就是乘以 0.8；:.2f 是保留两位小数。",
                "file": "课程/02-算算看/04-打折.py",
                "template": '''# 输入原价和折扣，算出实付
price = float(input("原价："))
discount = float(input("折扣（比如 8 表示 8 折）："))

pay = price * discount / 10

print(f"原价 {price:.2f} 元，打 {discount} 折后是 {pay:.2f} 元")
print(f"省了 {price - pay:.2f} 元")
''',
            },
        ],
    },
    # ------------------------------------------------------------------ 3
    {
        "id": "p3",
        "title": "猜数字",
        "subtitle": "第一次写判断和循环",
        "why": "这一课是分水岭：程序开始会「自己做决定」和「自己重复」，不再是从上跑到下。",
        "steps": [
            {
                "id": "p3s1",
                "title": "让它随机想一个数",
                "goal": "用 random 生成 1 到 100 之间的一个整数。",
                "hint": "random.randint(1, 100) 两头都包含。",
                "file": "课程/03-猜数字/01-随机数.py",
                "template": '''import random

answer = random.randint(1, 100)
print("我心里想好了一个 1 到 100 的数。")
print("（调试用）答案是：", answer)
''',
            },
            {
                "id": "p3s2",
                "title": "只猜一次",
                "goal": "接收一次输入，把它变成数字，和答案比大小。",
                "hint": "比较大小要用数字；拿文字去比，Python 会报 TypeError。",
                "file": "课程/03-猜数字/02-猜一次.py",
                "template": '''import random

answer = random.randint(1, 100)
guess = int(input("猜一个 1 到 100 的数："))

if guess == answer:
    print("猜对了！")
elif guess < answer:
    print("小了")
else:
    print("大了")

print("答案是", answer)
''',
            },
            {
                "id": "p3s3",
                "title": "猜到你猜对为止",
                "goal": "加上循环，让程序一直问，直到猜对才退出。",
                "hint": "循环里一定要有 break，否则永远出不来（会触发 5 秒超时）。",
                "file": "课程/03-猜数字/03-循环猜.py",
                "template": '''import random

answer = random.randint(1, 100)

while True:
    guess = int(input("猜一个 1 到 100 的数："))

    if guess == answer:
        print("猜对了！")
        break
    elif guess < answer:
        print("小了，再试试")
    else:
        print("大了，再试试")
''',
            },
            {
                "id": "p3s4",
                "title": "数一数猜了几次",
                "goal": "加一个计数器，最后告诉用户一共猜了几次。",
                "hint": "计数器要在循环外面先设成 0，循环里面再加 1。放在里面会被反复清零。",
                "file": "课程/03-猜数字/04-计数.py",
                "template": '''import random

answer = random.randint(1, 100)
tries = 0                 # 循环外面初始化

while True:
    guess = int(input("猜一个 1 到 100 的数："))
    tries = tries + 1     # 每猜一次加 1

    if guess == answer:
        print(f"猜对了！你一共猜了 {tries} 次")
        break
    elif guess < answer:
        print("小了")
    else:
        print("大了")
''',
            },
            {
                "id": "p3s5",
                "title": "小挑战：只给 5 次机会",
                "goal": "最多猜 5 次，用完就公布答案；另外输入字母时别让程序崩掉。",
                "hint": "两个新东西：while tries < 5，以及 try/except 接住 int() 的报错。",
                "file": "课程/03-猜数字/05-限次.py",
                "template": '''import random

answer = random.randint(1, 100)
tries = 0
limit = 5

while tries < limit:
    text = input(f"第 {tries + 1} 次，猜一个 1 到 100 的数：")

    try:
        guess = int(text)
    except ValueError:
        print("要输入数字哦")
        continue          # 输入错了不扣次数，重来

    tries = tries + 1

    if guess == answer:
        print(f"猜对了！你用了 {tries} 次")
        break
    elif guess < answer:
        print("小了")
    else:
        print("大了")
else:
    print(f"机会用完了，答案是 {answer}")
''',
            },
        ],
    },
    # ------------------------------------------------------------------ 4
    {
        "id": "p4",
        "title": "一份名单",
        "subtitle": "列表：把一堆同类的东西放一起",
        "why": "有了列表，才能处理「很多个」东西——这是从写脚本到写程序的转折。",
        "steps": [
            {
                "id": "p4s1",
                "title": "把名字放进列表",
                "goal": "建一个列表，打印出来看看长什么样。",
                "hint": "方括号里用逗号隔开，元素可以是文字也可以是数字。",
                "file": "课程/04-名单/01-列表.py",
                "template": '''names = ["小明", "小红", "小刚"]

print(names)
print(len(names))     # 一共有几个
''',
            },
            {
                "id": "p4s2",
                "title": "一个一个取出来",
                "goal": "用 for 循环把列表里的东西挨个打印出来。",
                "hint": "for 后面的名字是「这一轮拿到的那个」，随你起。",
                "file": "课程/04-名单/02-遍历.py",
                "template": '''names = ["小明", "小红", "小刚"]

for name in names:
    print(f"你好，{name}")

# 也可以配上序号
for i, name in enumerate(names):
    print(i, name)
''',
            },
            {
                "id": "p4s3",
                "title": "按位置取、往里加、删掉",
                "goal": "用下标取值，用 append 加，用 remove 删。",
                "hint": "下标从 0 开始；-1 表示最后一个。",
                "file": "课程/04-名单/03-增删.py",
                "template": '''names = ["小明", "小红", "小刚"]

print(names[0])     # 第一个
print(names[-1])    # 最后一个

names.append("小美")    # 加到最后
print(names)

names.remove("小红")    # 按内容删
print(names)

names.sort()            # 排序
print(names)
''',
            },
            {
                "id": "p4s4",
                "title": "小挑战：成绩统计",
                "goal": "算出最高分、最低分、平均分，并找出最高分是谁。",
                "hint": "max() 和 min() 直接能用；平均分是总和除以个数。",
                "file": "课程/04-名单/04-统计.py",
                "template": '''names = ["小明", "小红", "小刚", "小美"]
scores = [88, 95, 72, 90]

total = sum(scores)
average = total / len(scores)

print(f"总分 {total}，平均 {average:.1f}")
print(f"最高分 {max(scores)}，最低分 {min(scores)}")

# 找出最高分是谁
best = max(scores)
index = scores.index(best)
print(f"最高分是 {names[index]}，{best} 分")
''',
            },
        ],
    },
    # ------------------------------------------------------------------ 5
    {
        "id": "p5",
        "title": "通讯录",
        "subtitle": "字典 + 函数：让程序有条理",
        "why": "字典解决「有名字的字段」，函数解决「同一段逻辑用第二次」。这两样是写大程序的地基。",
        "steps": [
            {
                "id": "p5s1",
                "title": "用名字查号码",
                "goal": "建一个字典，用键取值。",
                "hint": "键要用方括号包起来：phone[\"小明\"]。",
                "file": "课程/05-通讯录/01-字典.py",
                "template": '''phone = {
    "小明": "13800000001",
    "小红": "13800000002",
}

print(phone["小明"])
print(len(phone))

# 取一个不存在的键，用 get 才不会报错
print(phone.get("小刚"))
''',
            },
            {
                "id": "p5s2",
                "title": "增、改、删、遍历",
                "goal": "往字典里加人、改号码、删人，再把所有人列出来。",
                "hint": "字典[key] = 值 是「有就改，没有就加」。",
                "file": "课程/05-通讯录/02-增删改.py",
                "template": '''phone = {"小明": "13800000001"}

phone["小红"] = "13800000002"     # 加
phone["小明"] = "13900000000"     # 改
del phone["小红"]                  # 删

for name, number in phone.items():
    print(f"{name}：{number}")
''',
            },
            {
                "id": "p5s3",
                "title": "把一段逻辑包成函数",
                "goal": "写一个函数，传进去参数，拿回来结果。",
                "hint": "def 名字(参数): 后面缩进的就是函数体；return 把结果交出去。",
                "file": "课程/05-通讯录/03-函数.py",
                "template": '''def make_card(name, number):
    # 这里的 name 和 number 是「传进来的东西」
    return f"{name}：{number}"

print(make_card("小明", "13800000001"))

# 函数里可以调用别的函数
def shout(text):
    return text + "！！"

print(shout(make_card("小红", "13800000002")))
''',
            },
            {
                "id": "p5s4",
                "title": "小挑战：能一直查的通讯录",
                "goal": "做一个菜单：1 查看全部、2 新增、3 查询、0 退出。",
                "hint": "用 while True 套 if/elif，退出用 break。所有分支都在同一个字典上操作。",
                "file": "课程/05-通讯录/04-菜单.py",
                "template": '''phone = {"小明": "13800000001"}

while True:
    print("\\n1 查看全部   2 新增   3 查询   0 退出")
    choice = input("选：")

    if choice == "1":
        for name, number in phone.items():
            print(f"{name}：{number}")
    elif choice == "2":
        name = input("名字：")
        number = input("号码：")
        phone[name] = number
        print("已保存")
    elif choice == "3":
        name = input("查谁：")
        print(phone.get(name, "没有这个人"))
    elif choice == "0":
        break
    else:
        print("没有这个选项")
''',
            },
        ],
    },
    # ------------------------------------------------------------------ 6
    {
        "id": "p6",
        "title": "文件与数据",
        "subtitle": "把结果存下来，下次还能用",
        "why": "程序一关，内存里的东西就没了。会读写文件，脚本才真正「能干活」。",
        "steps": [
            {
                "id": "p6s1",
                "title": "把几行字写进文件",
                "goal": "创建 data.txt，写进三行内容。",
                "hint": "用 with open(...) as f 打开，w 表示覆盖写。",
                "file": "课程/06-文件/01-写.py",
                "template": '''# with 的好处：代码块结束自动关文件，不用你手动 close

with open("data.txt", "w", encoding="utf-8") as f:
    f.write("苹果 5\\n")
    f.write("香蕉 3\\n")
    f.write("橙子 8\\n")

print("写好了，去左边文件夹里看看 data.txt")
''',
            },
            {
                "id": "p6s2",
                "title": "把它读回来",
                "goal": "打开刚才那个文件，把内容整个读出来。",
                "hint": "r 表示读；read() 一次性读全部，readlines() 按行读成列表。",
                "file": "课程/06-文件/02-读.py",
                "template": '''# 先确保文件存在（如果你跳过了上一步）
with open("data.txt", "w", encoding="utf-8") as f:
    f.write("苹果 5\\n香蕉 3\\n橙子 8\\n")

with open("data.txt", "r", encoding="utf-8") as f:
    text = f.read()

print(text)
''',
            },
            {
                "id": "p6s3",
                "title": "一行一行处理",
                "goal": "统计一共有多少种水果、总共有多少个。",
                "hint": "每行是「名字 空格 数量」，用 split() 切开，第二部分转成数字。",
                "file": "课程/06-文件/03-逐行.py",
                "template": '''with open("data.txt", "w", encoding="utf-8") as f:
    f.write("苹果 5\\n香蕉 3\\n橙子 8\\n")

total = 0
count = 0

with open("data.txt", "r", encoding="utf-8") as f:
    for line in f:
        line = line.strip()        # 去掉结尾的换行
        if not line:
            continue
        name, number = line.split()
        print(f"{name}：{number}")
        total = total + int(number)
        count = count + 1

print(f"共 {count} 种，合计 {total} 个")
''',
            },
            {
                "id": "p6s4",
                "title": "小挑战：小账本",
                "goal": "每次运行时记一笔账，追加到文件里，并算出累计支出。",
                "hint": "追加用 a 模式，不会覆盖之前的内容。",
                "file": "课程/06-文件/04-账本.py",
                "template": '''# a 模式 = 追加写在末尾
item = input("买了什么：")
money = input("花了多少：")

with open("账本.txt", "a", encoding="utf-8") as f:
    f.write(f"{item} {money}\\n")

total = 0
with open("账本.txt", "r", encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if line:
            name, value = line.rsplit(" ", 1)
            total = total + float(value)

print(f"今天这些一共花了 {total:.2f} 元")
''',
            },
        ],
    },
]
