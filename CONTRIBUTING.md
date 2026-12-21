# 验证与参与

## 检查源码

在源码根目录执行以下命令。前两条只依赖 Python 标准库。单元测试使用 PyYAML，建议在独立的 Python 环境中安装。

~~~powershell
python -B tools/verify.py
python -B tools/demo.py
python -m pip install -r requirements.txt
python -B -m unittest discover -s tests -v
~~~

测试中的两位模拟用户各有一份不同的技能清单。检查内容包括同名异义、手动标记、增删、排除、额外目录和空名单。详见[用户隔离测试](tests/test_user_isolation.py)。

默认跳过两类需要本机工具的集成测试。如果有 Codex CLI，可设置环境变量 `SKILL_POOL_NATIVE_TEST=1`。Windows 下可再把 `SKILL_DISCOVERY_WHEELHOUSE` 设为与本机 Python 匹配的 PyYAML wheel 所在目录，验证 PowerShell 初装和恢复。重新运行上述测试命令即可。这些检查使用临时配置，不调用模型。

## 反馈问题

请说明系统和客户端版本，写出可复现的虚构问题、期望和实际结果。请勿提交技能目录、凭据、真实对话、个人配置或备份。涉及敏感信息的报告请参考[安全说明](SECURITY.md)。
