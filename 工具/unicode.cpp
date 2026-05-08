#include <iostream>
#include <string>
#include <string_view>
#include <sstream>
#include <cctype>
#include <charconv>
#include <format>   // C++20
#include <algorithm>

// ---------- UTF-8 编解码（C++20 风格）----------
// 从 UTF-8 字符串中读取下一个码点
bool next_codepoint(std::string_view sv, size_t &pos, char32_t &cp) {
    if (pos >= sv.size()) return false;
    unsigned char c = sv[pos];
    if (c < 0x80) {
        cp = c;
        pos += 1;
        return true;
    } else if ((c & 0xE0) == 0xC0 && pos + 1 < sv.size()) {
        cp = ((c & 0x1F) << 6) | (sv[pos+1] & 0x3F);
        pos += 2;
        return true;
    } else if ((c & 0xF0) == 0xE0 && pos + 2 < sv.size()) {
        cp = ((c & 0x0F) << 12) | ((sv[pos+1] & 0x3F) << 6) | (sv[pos+2] & 0x3F);
        pos += 3;
        return true;
    } else if ((c & 0xF8) == 0xF0 && pos + 3 < sv.size()) {
        cp = ((c & 0x07) << 18) | ((sv[pos+1] & 0x3F) << 12) |
             ((sv[pos+2] & 0x3F) << 6) | (sv[pos+3] & 0x3F);
        pos += 4;
        return true;
    }
    return false;
}

// 将码点编码为 UTF-8 字符串（使用 std::string）
std::string codepoint_to_utf8(char32_t cp) {
    std::string r;
    if (cp < 0x80) {
        r += static_cast<char>(cp);
    } else if (cp < 0x800) {
        r += static_cast<char>(0xC0 | (cp >> 6));
        r += static_cast<char>(0x80 | (cp & 0x3F));
    } else if (cp < 0x10000) {
        r += static_cast<char>(0xE0 | (cp >> 12));
        r += static_cast<char>(0x80 | ((cp >> 6) & 0x3F));
        r += static_cast<char>(0x80 | (cp & 0x3F));
    } else if (cp <= 0x10FFFF) {
        r += static_cast<char>(0xF0 | (cp >> 18));
        r += static_cast<char>(0x80 | ((cp >> 12) & 0x3F));
        r += static_cast<char>(0x80 | ((cp >> 6) & 0x3F));
        r += static_cast<char>(0x80 | (cp & 0x3F));
    }
    return r;
}

// 检查字符串中是否含有 \uXXXX 模式
bool has_unicode_escape(std::string_view s) {
    for (size_t i = 0; i + 5 < s.size(); ++i) {
        if (s[i] == '\\' && s[i+1] == 'u' &&
            std::isxdigit(static_cast<unsigned char>(s[i+2])) &&
            std::isxdigit(static_cast<unsigned char>(s[i+3])) &&
            std::isxdigit(static_cast<unsigned char>(s[i+4])) &&
            std::isxdigit(static_cast<unsigned char>(s[i+5]))) {
            return true;
        }
    }
    return false;
}

// 解码：将 \uXXXX 转换为 UTF-8 字符
std::string decode(std::string_view input) {
    std::string out;
    for (size_t i = 0; i < input.size(); ++i) {
        if (i + 5 < input.size() && input[i] == '\\' && input[i+1] == 'u') {
            // 提取 4 个十六进制字符
            char hex[5] = {input[i+2], input[i+3], input[i+4], input[i+5], '\0'};
            char32_t cp;
            auto [ptr, ec] = std::from_chars(hex, hex + 4, cp, 16);
            if (ec == std::errc() && ptr == hex + 4) {
                out += codepoint_to_utf8(cp);
                i += 5;  // 跳过 \uXXXX 的 6 个字符
                continue;
            }
        }
        out += input[i];
    }
    return out;
}

// 编码：将非 ASCII UTF-8 字符转换为 \uXXXX
std::string encode(std::string_view input) {
    std::string out;
    size_t pos = 0;
    while (pos < input.size()) {
        char32_t cp;
        if (!next_codepoint(input, pos, cp)) {
            // 非法字节，原样保留
            out += input[pos];
            ++pos;
            continue;
        }
        if (cp <= 0x7F) {
            out += static_cast<char>(cp);
        } else {
            // 使用 std::format 生成 \uXXXX（C++20）
            out += std::format("\\u{:04X}", static_cast<unsigned int>(cp));
        }
    }
    return out;
}

// ---------- 主函数 ----------
int main(int argc, char *argv[]) {
    std::string input;

    // 用法1：直接命令行参数（多个参数用空格连接）
    if (argc >= 2) {
        for (int i = 1; i < argc; ++i) {
            if (i > 1) input += ' ';
            input += argv[i];
        }
    } else {
        // 用法2：从标准输入读取（支持 < 重定向和管道）
        std::stringstream ss;
        ss << std::cin.rdbuf();
        input = ss.str();
    }

    // 自动判断方向
    if (has_unicode_escape(input)) {
        std::cout << decode(input);
    } else {
        std::cout << encode(input);
    }

    return 0;
}