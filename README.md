# CAD Drafting Workflow

一个用于二维工程图返修和交付检查的 Codex Skill。适用于装配图局部修改、压力容器表格续画、阶梯轴与齿轮尺寸联审、法兰三视图。默认将新图分版保存到 D 盘可写项目目录，支持指定其他路径。

## 安装

1. 下载本仓库 ZIP 并解压，或克隆仓库。
2. 将含 SKILL.md 的 cad-drafting-workflow 子目录完整复制到 Codex 的个人 skills 目录。Windows 默认位置为 `%USERPROFILE%\.codex\skills\cad-drafting-workflow`。自定义 CODEX_HOME 时使用其下的 skills 目录。已有同名技能时先比较差异。
3. 打开新会话，输入 `$cad-drafting-workflow` 选择技能。若列表未刷新，重启 Codex。检查可让 Codex 只说明核验计划，不操作图纸。

## 示例

- `$cad-drafting-workflow 以我最后修改的 DXF 为底图，只按例图调整主视图剖面，保留尺寸和其他视图，附裁剪预览。`
- `$cad-drafting-workflow 只补右侧表格空白行，沿用现有字体和列宽，检查重复线。`
- `$cad-drafting-workflow 核对轴段总长、齿轮孔径和中心距，列出冲突，暂不改图。`

## 依赖与限制

本技能提供工作流程，实际读写需要可用的 CAD 软件、接口或兼容工具。它不安装 CAD、不附带第三方插件，也无法凭文字识别恢复未知几何。无法实测时只报告草稿。请自行复核工程设计与加工条件。

可选算术助手只用 Python 3 标准库。在仓库根目录运行：

```sh
python cad-drafting-workflow/scripts/check_dims.py 10,20,30 60 80 120 100
```

参数为各段长度、目标总长、两个外啮合齿轮参考直径和名义中心距，均为毫米。示例两项差值均为零。脚本不读取图纸，不校核强度或制造公差。

