import sys
import tty
import termios

def masked_input(prompt="Password: ", mask_char='●', toggle_key='t'):
    """输入密码，显示掩码，按 toggle_key 切换显示明文/掩码"""
    print(prompt, end='', flush=True)
    fd = sys.stdin.fileno()
    old_settings = termios.tcgetattr(fd)
    try:
        tty.setraw(fd)
        password = []
        show_plain = False
        while True:
            ch = sys.stdin.read(1)
            if ch == '\r' or ch == '\n':
                print()
                break
            elif ch == '\x03':
                raise KeyboardInterrupt
            elif ch == '\x7f':   # backspace
                if password:
                    password.pop()
                    # 移动光标回退并覆盖
                    sys.stdout.write('\b \b')
                    sys.stdout.flush()
            elif ch.lower() == toggle_key:
                show_plain = not show_plain
                # 重新绘制整行
                sys.stdout.write('\r' + prompt)
                for c in password:
                    if show_plain:
                        sys.stdout.write(c)
                    else:
                        sys.stdout.write(mask_char)
                sys.stdout.flush()
            else:
                password.append(ch)
                if show_plain:
                    sys.stdout.write(ch)
                else:
                    sys.stdout.write(mask_char)
                sys.stdout.flush()
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
    return ''.join(password)
    