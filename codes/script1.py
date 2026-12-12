import re

def find_largest_number(text: str) -> int:

    # 改进正则表达式，只匹配非注释行的 self.texts[数字]
    numbers = re.findall(r'^(?!\s*#).*self\.texts\[(\d+)\]', text, re.MULTILINE)
    numbers = [int(num) for num in numbers]
    return max(numbers) if numbers else 0

try:
    with open('./Editor.py', 'r', encoding='utf-8') as f:
        text = f.read()
        largest_number = find_largest_number(text)
        print(f"找到的最大数字是: {largest_number}")
except FileNotFoundError:
    print("错误: Editor.py 文件未找到")
except Exception as e:
    print(f"发生错误: {str(e)}")
