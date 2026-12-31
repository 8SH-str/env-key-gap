# env-key-gap

离线检查 Python 代码用到但 .env.example 没列出的环境变量。适合新成员配置环境、部署前检查和代码评审。仅需 Python 3.10+ 标准库。Windows 可将 python 换成 py。

## 安装到 Codex

在 PowerShell 或 Bash 运行，已有同名目录请先核对内容。

```sh
git clone https://github.com/8SH-str/env-key-gap.git "$HOME/.agents/skills/env-key-gap"
```

也可解压 ZIP，将含 SKILL.md 的文件夹复制到用户目录下的 .agents/skills/ 并命名为 env-key-gap。打开项目，在 Codex 中输入下面这句。如未发现技能，重启客户端。

```text
$env-key-gap 检查当前 Python 项目的 .env.example，按文件和行号列出漏项，给出空值模板，不修改文件。
```

## 试跑

进入技能目录执行

```sh
python -I scripts/check.py examples/demo
python -I scripts/check.py examples/demo --stub
python -B -m unittest discover -s tests -v
```

[示例代码](examples/demo/app.py) 第 3 行用索引读取 APP_REGION，未配置时可能抛出 KeyError。第 4 行读取 WORKERS 有默认值。两者均未在[模板](examples/demo/.env.example)声明，因此前两条命令均返回 1。对照[完整 JSON](examples/expected.json)。第二条只输出去重后的空赋值。

```dotenv
APP_REGION=
WORKERS=
```

把 examples/demo 换成项目根目录即可。请先核对默认值，空字符串可能覆盖默认值。退出码 0 表示支持的读取无发现，1 表示漏项、重复键或待确认的动态键，2 表示输入不完整或解析失败。--stub 没有输出也要查看退出码。

## 范围与隐私

- 递归解析 .py，识别 os.environ 下标、os.getenv、os.environ.get 和常见导入别名。区分大小写。动态键及非标准键记为 unresolved。别名遮蔽可能误报，封装函数、框架配置、其他语言和真实部署环境不在检查范围。
- 根目录需有 .env.example，每行 KEY=value，可加 export、空行或整行注释。仅支持单行赋值，键以 ASCII 字母或下划线开头，后续可含数字。文件限 UTF-8，单个最多 2 MB。至少需要一个 Python 文件，解释器需支持项目语法。
- 跳过符号链接及 .git、.venv、venv、node_modules、__pycache__、build、dist、.agents 目录。仅在可信本地目录运行。工具不执行目标代码、不联网、不读取 .env，不打印配置值。键名和相对路径可能含内部信息，分享前检查。
- MIT 许可。示例为合成数据。参考 [Codex Skills](https://developers.openai.com/codex/skills/) 和 [Chatwoot #15819](https://github.com/chatwoot/chatwoot/issues/15819) 记录的模板漏项。该案例说明配置文档问题，扫描器仅支持 Python。
