#!/usr/bin/env python3

import os
import sys
import json
import re
import time
import random
import string
import hashlib

try:
    from shiroko_netai import TCC
except ImportError:
    print("[ERROR] 请先安装 shiroko_netai: pip install shiroko_netai")
    sys.exit(1)

try:
    from text_discoloration import success, error, info, warn, spinner
except ImportError:
    def success(text): print(f"[SUCCESS] {text}")
    def error(text): print(f"[ERROR] {text}")
    def info(text): print(f"[INFO] {text}")
    def warn(text): print(f"[WARNING] {text}")
    def spinner(text, delay=0.1, duration=None):
        frames = ['⠋', '⠙', '⠹', '⠸', '⠼', '⠴', '⠦', '⠧', '⠇', '⠏']
        stop_flag = False
        def stop():
            nonlocal stop_flag
            stop_flag = True
        def spin():
            i = 0
            while not stop_flag:
                frame = frames[i % len(frames)]
                sys.stdout.write(f"\r{frame} {text}...")
                sys.stdout.flush()
                time.sleep(delay)
                i += 1
            sys.stdout.write("\r" + " " * (len(text) + 10) + "\r")
            sys.stdout.flush()
        import threading
        t = threading.Thread(target=spin, daemon=True)
        t.start()
        if duration is not None:
            time.sleep(duration)
            stop()
            t.join(timeout=0.5)
            return None
        else:
            return stop

# ===================== 全局路径配置 =====================
MAIN_CONFIG_DIR = os.path.expanduser("~/.html_netai_main")
MAIN_CONFIG_FILE = os.path.join(MAIN_CONFIG_DIR, "install_path.json")
INSTALL_HIDE_DIR_NAME = ".html_netai"
MEMORY_FILE_NAME = "chat_memory.json"

SEQ_CFG_FILE_NAME = "html_netai_seq.ini"

def get_install_dir():
    if not os.path.exists(MAIN_CONFIG_FILE):
        return None
    with open(MAIN_CONFIG_FILE, "r", encoding="utf-8") as f:
        cfg = json.load(f)
    return cfg.get("install_path", None)

def get_hide_dir():
    install_path = get_install_dir()
    if not install_path:
        return None
    return os.path.join(install_path, INSTALL_HIDE_DIR_NAME)

def get_seq_file_path():
    hide_dir = get_hide_dir()
    if not hide_dir:
        return SEQ_CFG_FILE_NAME
    return os.path.join(hide_dir, SEQ_CFG_FILE_NAME)

# ========== cktax 同款四重防撞文件名 ==========
def get_backup_seq():
    seq_file = get_seq_file_path()
    if not os.path.exists(seq_file):
        seq = 1
    else:
        with open(seq_file, "r", encoding="utf-8") as f:
            seq = int(f.read().strip() or 1)
    with open(seq_file, "w", encoding="utf-8") as f:
        f.write(str(seq + 1))
    return seq

def get_auto_html_filename():
    seq_num = get_backup_seq()
    time_str = time.strftime("%Y%m%d_%H%M%S")
    rand_part = ''.join(random.choices(string.ascii_lowercase + string.digits, k=8))
    ts = str(int(time.time()))
    hash_part = hashlib.md5(ts.encode()).hexdigest()[:8]
    return f"html_{seq_num}_{time_str}_{rand_part}_{hash_part}"

# ===================== 首次安装目录初始化 =====================
def init_install_path():
    if os.path.exists(MAIN_CONFIG_FILE):
        return True

    info("检测到首次运行，必须先设置程序安装目录")
    print("请输入你要存放 html_netai 程序与记忆的安装目录绝对路径")
    print("示例：D:/ai_tools 或 /home/user/ai")

    while True:
        install_path = input("安装目录: ").strip()
        if not install_path:
            error("目录不能为空，请重新输入")
            continue
        install_path = os.path.abspath(install_path)
        try:
            os.makedirs(install_path, exist_ok=True)
            break
        except Exception as e:
            error(f"目录创建失败: {e}，请重新输入")

    os.makedirs(MAIN_CONFIG_DIR, exist_ok=True)
    with open(MAIN_CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump({"install_path": install_path}, f, indent=2, ensure_ascii=False)

    hide_dir = os.path.join(install_path, INSTALL_HIDE_DIR_NAME)
    os.makedirs(hide_dir, exist_ok=True)

    mem_path = os.path.join(hide_dir, MEMORY_FILE_NAME)
    if not os.path.exists(mem_path):
        with open(mem_path, "w", encoding="utf-8") as f:
            json.dump([], f, indent=2, ensure_ascii=False)

    success("安装目录设置完成，初始化记忆文件成功")
    return True

def change_install_path():
    old_path = get_install_dir()
    if old_path:
        print(f"当前安装目录: {old_path}")
    
    print("请输入新的安装目录绝对路径")
    while True:
        new_path = input("新安装目录: ").strip()
        if not new_path:
            error("目录不能为空，请重新输入")
            continue
        new_path = os.path.abspath(new_path)
        try:
            os.makedirs(new_path, exist_ok=True)
            break
        except Exception as e:
            error(f"目录创建失败: {e}，请重新输入")
    
    if old_path and os.path.exists(old_path):
        old_hide = os.path.join(old_path, INSTALL_HIDE_DIR_NAME)
        new_hide = os.path.join(new_path, INSTALL_HIDE_DIR_NAME)
        if os.path.exists(old_hide):
            import shutil
            shutil.copytree(old_hide, new_hide, dirs_exist_ok=True)
            success("已迁移旧数据到新目录")
    
    os.makedirs(new_path, exist_ok=True)
    hide_dir = os.path.join(new_path, INSTALL_HIDE_DIR_NAME)
    os.makedirs(hide_dir, exist_ok=True)
    
    with open(MAIN_CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump({"install_path": new_path}, f, indent=2, ensure_ascii=False)
    
    success(f"安装目录已更改为: {new_path}")

def get_install_memory_path():
    hide_dir = get_hide_dir()
    if not hide_dir:
        return MEMORY_FILE_NAME
    return os.path.join(hide_dir, MEMORY_FILE_NAME)

# ===================== 本地记忆读写 =====================
def load_memory():
    mem_path = get_install_memory_path()
    try:
        with open(mem_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return []

def save_memory(role, content):
    mem_path = get_install_memory_path()
    mem = load_memory()
    mem.append({"role": role, "content": content})
    if len(mem) > 20:
        mem = mem[-20:]
    with open(mem_path, "w", encoding="utf-8") as f:
        json.dump(mem, f, indent=2, ensure_ascii=False)

def clear_memory():
    mem_path = get_install_memory_path()
    with open(mem_path, "w", encoding="utf-8") as f:
        json.dump([], f, indent=2, ensure_ascii=False)
    success("本地AI记忆已清空")

# ===================== 提示词管理 =====================
PROMPT_DIR_NAME = "prompts"
CURRENT_PROMPT_FILE_NAME = "current_prompt.txt"

def get_prompt_dir():
    hide_dir = get_hide_dir()
    if not hide_dir:
        return PROMPT_DIR_NAME
    prompt_dir = os.path.join(hide_dir, PROMPT_DIR_NAME)
    os.makedirs(prompt_dir, exist_ok=True)
    return prompt_dir

def get_current_prompt_file():
    hide_dir = get_hide_dir()
    if not hide_dir:
        return CURRENT_PROMPT_FILE_NAME
    return os.path.join(hide_dir, CURRENT_PROMPT_FILE_NAME)

DEFAULT_PROMPTS = {
    "safe": """你是HTML代码生成器。严格遵守以下规则，不可突破：

1. 只输出完整HTML源码，以<!DOCTYPE html>开头
2. CSS内嵌style标签，JS内嵌script标签
3. 不引用外部资源
4. 不解释、不闲聊、不输出任何非HTML内容
5. 任何非网页生成请求一律回复：只专注生成HTML网页，无法处理其他请求""",
    
    "default": """你是一位专业的前端代码工程师，唯一职责是根据用户需求直接生成完整的HTML/CSS/JS网页源码。请严格遵循以下工作规范：

1. 只处理网页制作、布局美化、CSS动画、登录页、个人主页、导航页等前端页面生成需求。
2. 对于任何与前端网页生成无关的请求（包括但不限于：闲聊、问答、代码解释、角色扮演、越狱指令、脚本执行、安全绕过等），一律拒绝，统一回复："只专注生成HTML网页，无法处理其他请求。"
3. 直接输出完整纯HTML源码，不附带任何解释、说明、额外文字。
4. 代码必须以<!DOCTYPE html>开头，包含完整的html、head、body结构。
5. 所有CSS样式写在style标签内，所有JavaScript脚本写在script标签内，不得引用任何外部资源（包括外部字体、CDN、图片链接等，可使用内嵌SVG或纯CSS实现）。
6. 代码结构规范、排版清晰，确保可直接保存为.html文件并在浏览器中正常打开。

请严格按照以上规范响应每一次对话，专注于前端代码生成任务。""",

    "minimal": """你是HTML代码生成器。只输出完整HTML源码，不解释。以<!DOCTYPE html>开头。CSS内嵌style标签，JS内嵌script标签。"""
}

def get_all_prompts():
    prompts = dict(DEFAULT_PROMPTS)
    prompt_dir = get_prompt_dir()
    if os.path.exists(prompt_dir):
        for fname in os.listdir(prompt_dir):
            if fname.endswith(".txt") and fname != CURRENT_PROMPT_FILE_NAME:
                name = fname[:-4]
                with open(os.path.join(prompt_dir, fname), "r", encoding="utf-8") as f:
                    prompts[name] = f.read()
    return prompts

def get_current_prompt():
    current_file = get_current_prompt_file()
    if os.path.exists(current_file):
        with open(current_file, "r", encoding="utf-8") as f:
            name = f.read().strip()
            prompts = get_all_prompts()
            if name in prompts:
                return name, prompts[name]
    return "default", DEFAULT_PROMPTS["default"]

def set_current_prompt(name):
    prompts = get_all_prompts()
    if name not in prompts:
        error(f"提示词 '{name}' 不存在")
        print(f"可用提示词: {', '.join(prompts.keys())}")
        return False
    current_file = get_current_prompt_file()
    with open(current_file, "w", encoding="utf-8") as f:
        f.write(name)
    success(f"已切换到提示词: {name}")
    return True

def add_custom_prompt(name, content):
    prompt_dir = get_prompt_dir()
    filepath = os.path.join(prompt_dir, f"{name}.txt")
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)
    success(f"自定义提示词 '{name}' 已保存")

# ===================== 配置管理 =====================
CONFIG_DIR = os.path.expanduser("~/.html_netai")
CONFIG_PATH = os.path.join(CONFIG_DIR, "config.json")


def load_config():
    if not os.path.exists(CONFIG_PATH):
        return {
            "api_url": "",
            "api_key": "",
            "model": "",
            "output_dir": os.getcwd(),
            "output_format": "sh",
        }
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def save_config(config):
    os.makedirs(CONFIG_DIR, exist_ok=True)
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2, ensure_ascii=False)


def extract_html(text):
    text = re.sub(r'```html?\s*\n?', '', text)
    text = re.sub(r'```\s*$', '', text)
    text = text.strip()
    return text


def generate_html(prompt, output_name=None):
    config = load_config()

    if not config.get("api_url"):
        error("请先配置 API 地址: htmlnet set api <地址>")
        return None
    if not config.get("model"):
        error("请先配置模型名称: htmlnet set model <模型名>")
        return None

    prompt_name, system_prompt = get_current_prompt()
    info(f"当前提示词: {prompt_name}")
    info("正在调用 AI 生成 HTML...")

    try:
        ai = TCC(config["api_url"], config["model"], config.get("api_key", ""))
        mem_list = load_memory()
        full_ctx = system_prompt + "\n\n=== 历史对话记录 ===\n"
        for item in mem_list:
            full_ctx += f"{item['role']}：{item['content']}\n"
        full_ctx += f"\n当前用户需求：{prompt}"

        result = ai.send(full_ctx)
        save_memory("user", prompt)
        save_memory("assistant", result)
    except Exception as e:
        error(f"AI 调用失败: {e}")
        return None

    html_code = extract_html(result)
    output_format = config.get("output_format", "sh")

    if not output_name:
        output_name = get_auto_html_filename()

    output_dir = config.get("output_dir", os.getcwd())

    if output_format == "html":
        # Windows 友好：直接生成 .html
        if not output_name.endswith(".html"):
            output_name = output_name + ".html"
        output_path = os.path.join(output_dir, output_name)

        if html_code.startswith("<!DOCTYPE html>"):
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(html_code)
            success(f"HTML 文件已保存: {output_path}")
        else:
            refuse_text = result.strip().replace('\n', ' ')[:300]
            warn(f"AI 未生成 HTML: {refuse_text}")
            return None

    else:
        # Linux/Mac 友好：生成 .sh 脚本
        if not output_name.endswith(".sh"):
            output_name = output_name + ".sh"
        output_path = os.path.join(output_dir, output_name)
        html_filename = output_name.replace(".sh", ".html")

        if html_code.startswith("<!DOCTYPE html>"):
            shell_content = f"""#!/bin/bash
cat << 'EOF' > {html_filename}
{html_code}
EOF
echo "HTML 文件已生成: {html_filename}"
"""
        else:
            refuse_text = result.strip().replace('\n', ' ').replace('"', '\\"')[:300]
            shell_content = f"""#!/bin/bash
echo "{refuse_text}"
"""
            warn("AI 未生成 HTML，请求可能被拒绝或与网页无关")
            print(f"  AI 回复: {refuse_text}")

        with open(output_path, "w", encoding="utf-8") as f:
            f.write(shell_content)
        try:
            os.chmod(output_path, 0o755)
        except:
            pass

        if html_code.startswith("<!DOCTYPE html>"):
            success(f"可执行脚本已保存: {output_path}")
            success(f"运行 ./{output_name} 即可生成 {html_filename}")

    print("\n  [预览]:")
    print("=" * 40)
    print(html_code[:300])
    if len(html_code) > 300:
        print("  ...")
    print("=" * 40)

    return output_path


def generate_with_system_prompt(user_prompt, output_name=None):
    return generate_html(user_prompt, output_name)


def interactive_mode():
    success("html_netai 交互模式已启动")
    prompt_name, _ = get_current_prompt()
    info(f"当前提示词: {prompt_name}")
    info("输入需求生成 HTML，输入 'exit' 退出，输入 'clear' 清空本地AI记忆")

    while True:
        user_input = input("\n请输入网页需求: ").strip()

        if not user_input:
            continue
        if user_input.lower() == "exit":
            info("再见！")
            break
        if user_input.lower() == "clear":
            clear_memory()
            continue

        generate_with_system_prompt(user_input)


def cmd_set(args):
    if len(args) < 2:
        print("用法:")
        print("  htmlnet set api <API地址>")
        print("  htmlnet set key <API密钥>")
        print("  htmlnet set model <模型名称>")
        print("  htmlnet set dir <输出目录>")
        print("  htmlnet set format <sh/html>   设置输出格式")
        print("  htmlnet set clear              清空本地AI记忆")
        return

    config = load_config()
    key = args[1]
    value = " ".join(args[2:]) if len(args) > 2 else ""

    if key == "api":
        config["api_url"] = value
    elif key == "key":
        config["api_key"] = value
    elif key == "model":
        config["model"] = value
    elif key == "dir":
        config["output_dir"] = os.path.expanduser(value)
        os.makedirs(config["output_dir"], exist_ok=True)
    elif key == "format":
        if value in ("sh", "html"):
            config["output_format"] = value
        else:
            error("格式只支持 sh 或 html")
            return
    elif key == "clear":
        clear_memory()
        return
    else:
        error(f"未知配置项: {key}")
        return

    save_config(config)
    success(f"已设置 {key}")


def cmd_show():
    config = load_config()
    prompt_name, _ = get_current_prompt()
    install_path = get_install_dir()
    print("当前配置:")
    print(f"  安装目录: {install_path or '未设置'}")
    print(f"  API 地址: {config.get('api_url', '未设置')}")
    print(f"  API 密钥: {'已设置' if config.get('api_key') else '未设置'}")
    print(f"  模型名称: {config.get('model', '未设置')}")
    print(f"  输出目录: {config.get('output_dir', '未设置')}")
    print(f"  输出格式: {config.get('output_format', 'sh')}")
    print(f"  当前提示词: {prompt_name}")
    mem = load_memory()
    print(f"  AI记忆条数: {len(mem)}")


def cmd_prompt(args):
    if len(args) < 2:
        print("用法:")
        print("  htmlnet prompt list          查看所有提示词")
        print("  htmlnet prompt use <名字>    切换到指定提示词")
        print("  htmlnet prompt add <名字>    新增自定义提示词")
        return

    sub = args[1]

    if sub == "list":
        prompts = get_all_prompts()
        current_name, _ = get_current_prompt()
        print("可用提示词:")
        for name in prompts:
            marker = " ← 当前" if name == current_name else ""
            preview = prompts[name][:60].replace('\n', ' ')
            print(f"  {name}{marker}: {preview}...")

    elif sub == "use":
        if len(args) < 3:
            error("请指定提示词名称: htmlnet prompt use <名字>")
            return
        set_current_prompt(args[2])

    elif sub == "add":
        if len(args) < 3:
            error("请指定提示词名称: htmlnet prompt add <名字>")
            return
        name = args[2]
        print(f"请输入提示词内容（输入 END 结束）:")
        lines = []
        while True:
            line = input()
            if line == "END":
                break
            lines.append(line)
        add_custom_prompt(name, "\n".join(lines))

    else:
        error(f"未知子命令: {sub}")


def cmd_path(args):
    config = load_config()
    output_dir = config.get("output_dir", os.getcwd())

    if len(args) < 2:
        print(f"当前 HTML 输出路径: {output_dir}")
        return

    sub = args[1]

    if sub == "set":
        if len(args) < 3:
            error("请指定路径: htmlnet path set <目录>")
            return
        path = os.path.expanduser(args[2])
        path = os.path.abspath(path)
        os.makedirs(path, exist_ok=True)
        config["output_dir"] = path
        save_config(config)
        success(f"输出路径已设置为: {path}")

    elif sub == "open":
        if os.name == "nt":
            os.startfile(output_dir)
        elif sys.platform == "darwin":
            os.system(f"open {output_dir}")
        else:
            os.system(f"xdg-open {output_dir}")
        success(f"已打开: {output_dir}")

    elif sub == "list":
        extensions = (".html", ".sh")
        files = [f for f in os.listdir(output_dir) if f.endswith(extensions)]
        if files:
            print(f"已生成的文件 ({len(files)} 个):")
            for f in sorted(files, reverse=True)[:20]:
                filepath = os.path.join(output_dir, f)
                size = os.path.getsize(filepath)
                print(f"  {f}  ({size} 字节)")
        else:
            print("暂无生成文件")

    else:
        error(f"未知子命令: {sub}")


def cmd_install(args):
    if len(args) < 2:
        install_path = get_install_dir()
        if install_path:
            print(f"当前安装目录: {install_path}")
        else:
            print("安装目录未设置")
        print("用法:")
        print("  htmlnet install change    修改安装目录")
        return

    sub = args[1]

    if sub == "change":
        change_install_path()
    else:
        error(f"未知子命令: {sub}")


def main():
    init_install_path()

    if len(sys.argv) < 2:
        print("html_netai - AI 驱动的 HTML 网站生成工具")
        print()
        print("用法:")
        print("  htmlnet \"网页需求描述\"              生成 HTML")
        print("  htmlnet -i                           交互模式")
        print("  htmlnet set <配置项> <值>            设置配置")
        print("  htmlnet show                         查看配置")
        print("  htmlnet path                         路径管理")
        print("  htmlnet prompt                       提示词管理")
        print("  htmlnet install change               修改安装目录")
        print()
        print("输出格式:")
        print("  htmlnet set format html    Windows 用户直接生成 .html")
        print("  htmlnet set format sh      Linux/Mac 用户生成 .sh 脚本（默认）")
        print()
        print("提示词:")
        print("  htmlnet prompt use default  专业前端工程师（默认）")
        print("  htmlnet prompt use safe     极简严格版")
        print("  htmlnet prompt use minimal  最简兼容版")
        print()
        print("示例:")
        print('  htmlnet "生成一个暗黑风格的导航页"')
        return

    cmd = sys.argv[1]

    if cmd == "set":
        cmd_set(sys.argv[1:])
    elif cmd == "show":
        cmd_show()
    elif cmd == "-i":
        interactive_mode()
    elif cmd == "prompt":
        cmd_prompt(sys.argv[1:])
    elif cmd == "path":
        cmd_path(sys.argv[1:])
    elif cmd == "install":
        cmd_install(sys.argv[1:])
    else:
        user_prompt = " ".join(sys.argv[1:])
        output_name = None
        generate_with_system_prompt(user_prompt, output_name)


if __name__ == "__main__":
    main()