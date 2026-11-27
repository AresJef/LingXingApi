# PlacementOptions 历史回归输入

本目录独立保留首轮响应的脱敏副本，不属于已验收的固定采集集合。`reference.json` 中三个商品的 `parentAsin`、`productName`、`sku`、`title`、`url` 共 15 个原始值均为 null；`control-end.json` 的对应值均为非空字符串。原批次的完整业务 `data` 不一致，`control_stability` 为 `inconclusive`，不能作为成功采集发布。

`manifest.json` 保存两份私有原文、原清单及本目录 fixture 的 SHA-256，并记录所用脱敏配置和实现的 SHA。原文位于本机私有 evidence，普通离线回归只读取本目录，无须访问原文。两份样本共同使用既有显式脱敏规则与同一 Formatter；保留字段、JSON 类型、null、数量、费用和时区结构。

`tests/test_fba_placement_options_fixtures.py` 用同一参数化测试逐字段核验输入：null 仅在 SDK 输出中变成空字符串，字符串原值保留，原始输入不被改写。`synthetic-mixed` 是从本目录完整脱敏样本派生的合成情况，在三个商品上分别设置 2、2、1 个 null，其余字段保留字符串；它不是服务端观测样本。

`tools/tests/test_fba_placement_options_workflow.py` 用同一参数化测试覆盖四种首尾组合：稳定的 null/null 与字符串/相同字符串通过；两个方向的 null/字符串变化均停止发布并保留旧 raw/pass/fixture 和本轮证据。测试传输只适配固定矩阵的计划、方案及货件标识，保留其余响应。每组都从实际输入重新计算 manifest 检查项和覆盖情况，继续要求完整业务 `data` 一致。

本目录不覆盖既有 raw、pass、公开 fixture 或私有历史 evidence；不证明其他状态、多个方案、非零费用或非空时区规则的服务端行为。
