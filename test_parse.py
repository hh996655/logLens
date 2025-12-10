import re

# 测试新的日志解析器
log_patterns = {
    'python_logging': re.compile(
        r'(?P<time>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2},\d{3}) '
        r'(?P<level>[A-Z]+) (?P<module>[\w\.]+):(?P<line>\d+) - '
        r'(?P<message>.*)'
    ),
    'bracketed_format': re.compile(
        r'(?P<time>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) \[(?P<level>[A-Z]+)\] \[(?P<module>[\w\.py]+):(?P<line>\d+)\] - (?P<message>.*)'
    ),
    'error_with_time': re.compile(
        r'(?P<level>ERROR|Error|error)[:\s]*(?P<time>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})[:\s]*-[:\s]*(?P<message>.*)'
    ),
    'with_line': re.compile(
        r'(?P<line>\d+): (?P<level>ERROR|Error|error)[:\s]*(?P<message>.*)'
    ),
    'simple_error': re.compile(
        r'(?P<level>ERROR|Error|error)[:\s]*(?P<message>.*)'
    )
}

# 测试日志行
test_lines = [
    # Python logging 格式
    '2025-12-10 10:30:25,123 ERROR myapp.utils:45 - 数据库连接超时',

    # 带括号的格式
    '2025-12-10 09:15:30 [ERROR] [server.py:234] - 端口8080已被占用',

    # Error with time 格式
    'Error: 2025-12-10 11:20:15 - 无法打开配置文件: config.yaml',

    # 带行号的格式
    '1: Error: 配置文件加载失败',

    # 简单错误格式
    'ERROR: 网络连接失败'
]

# 测试解析
for line in test_lines:
    print(f"\n测试行: {line}")
    for pattern_name, pattern in log_patterns.items():
        match = pattern.match(line)
        if match:
            print(f"匹配模式: {pattern_name}")
            print(f"解析结果: {match.groupdict()}")
            break
    else:
        print("未匹配任何模式")
