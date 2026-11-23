# Hermes 文献阅读室

在浏览器中阅读 Hermes 收集的 Markdown 总结，并打开对应的原始 PDF。

支持中文全文搜索、集合筛选、逐篇总结与索引/汇编筛选、标题/年份/更新时间排序、文章目录、Markdown 表格与代码块、分享文章链接和浏览器打印。每篇文章可设置阅读评价并保存自定义批注，数据写入独立的 SQLite 数据库，无需额外数据库服务；原始文献目录只读挂载。所有渲染在本地完成，无外部 CDN 请求。公式保留原文记法，目前不做 LaTeX 排版。

## Docker 部署

在当前项目根目录执行：

```bash
cd /mnt/data/research-collections/summary-browser
mkdir -p state
LOCAL_UID="$(id -u)" LOCAL_GID="$(id -g)" docker compose up -d --build
```

浏览器打开 **http://localhost:8080**。停止服务：`docker compose down`。

默认读取上一级目录 `research-collections`，识别所有 `<集合>/summaries/**/*.md` 文件，也包括 README 和 ALL-SUMMARIES 汇编。新增/更新/删除总结后点击「刷新文献」或刷新页面，无需重建镜像。

自定义文献根目录和端口：

```bash
LOCAL_UID="$(id -u)" LOCAL_GID="$(id -g)" COLLECTIONS_DIR=/absolute/path/to/research-collections PORT=8090 docker compose up -d --build
```

默认仅监听服务器回环地址。远程服务器部署后，可以在自己的电脑运行：

```bash
ssh -L 8080:127.0.0.1:8080 user@server
```

然后打开本机 `http://localhost:8080`。如果需要局域网访问，可使用 `BIND_ADDRESS=0.0.0.0 docker compose up -d --build`；该服务不包含登录功能，监听地址决定谁能访问文献。

### Tailscale 访问

同时发布到 localhost 和本机 Tailscale IPv4 地址的 8080 端口：

```bash
cd /mnt/data/research-collections/summary-browser
mkdir -p state
TAILSCALE_IP="$(tailscale ip -4)" LOCAL_UID="$(id -u)" LOCAL_GID="$(id -g)" \
  docker compose -f compose.yaml -f compose.tailscale.yaml up -d --build
```

在已连接 Tailscale 且具有访问权限的设备上，打开 `http://<本机 Tailscale IPv4>:8080`。可以运行 `tailscale ip -4` 查看该地址；本机仍可访问 `http://localhost:8080`。更改端口时在同一启动命令中设置 `PORT`。

后续更新或重建时继续使用这两个 `-f` 参数（重建可加 `--build`）；只使用基础 `compose.yaml` 会恢复为仅 localhost 的默认配置。该配置要求 Tailscale 已启动且地址可用，访问权限由现有 Tailscale 策略控制。

Compose 通过 `LOCAL_UID` / `LOCAL_GID` 使用当前文献所有者的身份运行（默认 `1000:1000`），从而读取 Hermes 创建的 `600` 权限文件，无需放宽原文献的权限。如果文献属于另一个用户，请使用该文件所有者的 UID/GID。挂载目录需要可进入，文件需要对容器运行用户可读。单独使用 Dockerfile 构建并通过 `docker run` 启动时，也需要传入 `--user "$(id -u):$(id -g)"`。

如果索引能打开，而逐篇总结显示 404 或权限不足，请重新执行上面的启动命令，让容器应用新的 UID/GID 配置；无需删除容器数据或修改文件权限。

## 阅读标注与自定义批注

文章标题下方的「我的阅读标注」提供五个默认评价：**未标注、值得研究、待细读、一般、暂不关注**。可以在「自定义批注」中记录研究想法或疑问（最多 20000 字），点击「保存标注」写入数据库。离开未保存的编辑时会提示；如果另一页面已修改同一篇文章，会提示冲突并保留当前输入，避免覆盖已保存内容。

左侧「阅读标注」可以筛选文章，搜索框同时搜索总结全文和已保存的批注。标注是服务共享的数据，在电脑或手机上访问同一个服务时可看到同一份记录，目前不区分用户。

默认数据库保存在宿主机 **`summary-browser/state/annotations.sqlite3`**，通过单独的可写挂载映射到容器 `/state`。重建镜像、重启或 `docker compose down` 不会删除宿主机的记录。`state` 目录需要对容器运行用户可写；可以通过 `ANNOTATIONS_DIR=/absolute/path/to/state` 指定另一个已有可写目录。数据库及批注不会打包进镜像或提交到 Git。

标注优先以总结中的原 PDF SHA256 关联：同一 PDF 在不同合集里共享标注，重新生成或重命名总结不影响已保存数据。不同 PDF 版本独立标注。没有 PDF SHA256 时依次使用 `Paper ID` 或总结相对路径。索引与汇编拥有独立的标注，不继承其中第一篇文章的评价。

升级本功能时，重新执行原有的 Compose 启动命令并加上 `--build`；如果使用 Tailscale，继续保留两个 `-f` 参数。备份时先停止服务，再复制整个 `state` 目录，完成后重新启动。恢复时把数据放回相同目录，并确认运行用户有读写权限。

## 不使用 Docker

Python 3.10 或更新版本，无需安装依赖：

```bash
python summary-browser/app.py --root /mnt/data/research-collections --port 8080
```

程序默认监听 `127.0.0.1`。`--host 0.0.0.0` 可用于需要其他设备访问的部署。
默认在程序目录的 `state/annotations.sqlite3` 保存标注，也可以通过 `--db /absolute/path/to/annotations.sqlite3` 指定数据库文件位置。

## 文件结构

```text
research-collections/
  collection-a/
    summaries/*.md
    papers/*.pdf
  collection-b/
    summaries/*.md
    papers/*.pdf
  summary-browser/
```

总结元信息采用 Hermes 已有的 `Title:`、`Authors:`、`Year:`、`Source PDF:`、`Summary status:` 格式。没有元信息的 Markdown 使用首个一级标题或文件名。原 PDF 的绝对路径会按当前集合映射到挂载目录，因此容器内部 `/data` 路径不会破坏 PDF 按钮。总结之间的相对 Markdown 链接也会在阅读器中打开。

只提供 `summaries` 下的 Markdown，以及 `papers`、`seeds` 下的 PDF，禁止读取隐藏文件、元数据目录和目录外符号链接。Markdown 原始 HTML 会转义，且页面设置了内容安全策略。

## 验证

```bash
cd summary-browser
python -m unittest discover -s tests -v
docker compose config --quiet
```

`/healthz` 用于容器健康检查。测试覆盖文件扫描、全文搜索、HTTP 请求处理、PDF 路径映射与范围请求、刷新发现新增文件、目录越界限制、标注保存与持久化、跨合集共享、批注搜索、评价筛选、输入校验及并发编辑冲突。

Markdown 引擎来自 [python-markdown2](https://github.com/trentm/python-markdown2)，MIT 许可证，源码已随项目存放在 `vendor/markdown2.py`，无需构建时下载依赖。版本与来源记录见 `vendor/README.md`。


## 当前版本、历史版本与文章标注

默认文献列表按 summarizer 的 `summary-manifest.jsonl` 显示当前已提交摘要
（`SUMMARIZED` 或 `PARTIAL`），不根据文件修改时间发布新修订稿。
修订完成并提交 manifest 后，点击刷新即可看到新版本；旧版通过文章页的
“历史版本”选择框访问。修订进行中仍显示已提交版本；`PENDING` 记录若保留
`previous_versions`，则回退到其中最近的有效版本。摘要哈希不符时不会发布该文件。

评分、批注仍以源 PDF 的 SHA256 作为文章身份，同一 PDF 的所有摘要版本共享
同一条标注，包括乐观并发保护；现有 SQLite 数据无需迁移。此处不处理 PDF
本身更新后的跨版本身份关联，也不通过标题相似度合并文章。

Compose 新增只读目录挂载 `SUMMARIZER_STATE_DIR`（默认
`../../paper-summarizer/state`）到 `/summarizer-state`，以支持原子替换的 manifest。
直接运行时可用 `--manifest /path/to/summary-manifest.jsonl` 指定清单。
历史备份仅在 manifest 引用、位于 state/history 且 SHA256 校验通过时可读取；
其他 summarizer 状态文件不通过 HTTP 暴露。

兼容未登记摘要：按同一集合内的源 PDF 身份合并，优先较高 schema，再按修改时间
选择一个版本；带 `-revision-` 的未提交修订稿不会自动发布。索引/汇编继续显示。
若清单暂时不可读取，界面提示并沿用进程内最后一次有效清单。
旧摘要文件保留；不会修改 collector、PDF 或 summarizer manifest。


## Git-managed deployment

This directory is now maintained in hermes-research-workflow. Use explicit absolute
COLLECTIONS_DIR, ANNOTATIONS_DIR and SUMMARIZER_STATE_DIR in the ignored deployment
env file; see ../docs/installation.md. Local collection state/summary-manifest.jsonl
files are discovered automatically and override legacy rows for the same source.
History is read from the owning manifest's state/history. No annotation migration.
