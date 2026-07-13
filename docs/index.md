# 叠鱼 文档

<div class="hero" markdown>

面向 AI 与 Agent 的 Django 业务开发框架，统一项目结构、工程质量、认证、异步任务、
后台管理和部署约定。

[快速开始](#local-start){ .md-button .md-button--primary }
[查看源码](https://github.com/Zhouguangminggit/pisces-business){ .md-button }

</div>

叠鱼 将电商、内容、运营等常见业务的基础能力沉淀为可复用的工程模板。本站集中展示
开发环境、工具链、部署说明以及文档编写指南，帮助你快速从本地开发走向生产上线。

## 文档入口

<div class="grid cards" markdown>

- :material-rocket-launch:{ .lg .middle } **快速部署**

  ______________________________________________________________________

  从 0 到 1 完成生产部署，了解关键环境变量与运维命令。

  [:octicons-arrow-right-24: 查看部署说明](deploy.md)

- :material-laptop:{ .lg .middle } **开发环境**

  ______________________________________________________________________

  在 macOS 或 Windows 上安装依赖并启动项目。

  [:octicons-arrow-right-24: 选择环境](environments/index.md)

- :material-tools:{ .lg .middle } **开发工具**

  ______________________________________________________________________

  使用 uv、Makefile、Ruff、mypy 和 pytest 保持交付一致。

  [:octicons-arrow-right-24: 查看工具](tools/index.md)

- :material-book-open-page-variant:{ .lg .middle } **编写文档**

  ______________________________________________________________________

  使用 Material 组件编写和部署业务主题文档。

  [:octicons-arrow-right-24: 文档指南](mkdocs/guide.md)

</div>

## 本地启动 { #local-start }

完成项目依赖安装后，在仓库根目录运行：

```bash
make docs-serve
```

访问 <http://127.0.0.1:8001/>。文档服务固定使用 `8001`，不会与默认运行在 `8000`
端口的 Django 开发服务器冲突。

## 构建与验证

```bash
make docs-build
make check
```

`make docs-build` 以严格模式生成 `site/` 静态站点，本地可直接打开 `site/index.html`
查看完整文档。提交前建议同时运行 `make check` 执行代码检查与测试。

详细配置、写作功能和部署方式见 [MkDocs + Material 使用说明](mkdocs/guide.md)。
