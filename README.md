# 布谷 (Buugoo) · 马原备考通 —《马克思主义基本原理》离线备考与机考模拟系统

[![CI Quality Gate](https://github.com/HugehardJiang/mayuan-exam-prep/actions/workflows/ci.yml/badge.svg)](https://github.com/HugehardJiang/mayuan-exam-prep/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-zinc.svg)](LICENSE)

由 **布谷 (Buugoo)** 出品，基于 **BUI 2.0 极简黑白建筑美学（Zinc / Monochrome Architectural UI）** 全面打造的 **布谷 (Buugoo) · 马原备考通**（《马克思主义基本原理》备考与全真机考模拟系统）。纯前端静态构建，支持 **PWA 离线安装**、**Linux 服务器一键部署与平滑升级**、**Docker Compose 容器化部署** 以及 **Windows / macOS / 单文件离线使用**。

完整收录 **三套期末题库共 1,826 题**（去重后 1,636 题），覆盖「先背知识点（挖空自测）→ 章节刷题（24 秒配速 + 考点速查）→ 30 分钟全真机考模拟 → 错题本与艾宾浩斯抗遗忘复习」全流程。

---

## 🌐 在线直连版（免部署，打开即用）

- **GitHub Pages 在线版**：**https://hugehardjiang.github.io/mayuan-exam-prep/**
  - 电脑、iPad、手机浏览器直接访问即可，支持 PWA 添加到主屏幕离线缓存；所有做题进度、错题与模考记录均存储在本地浏览器 `localStorage` 中。

---

## ✨ BUI 2.0 架构与设计升级亮点

- **纯黑白锌色建筑级界面**：彻底移除旧版视觉噪点，采用高对比度 Light（`#FFFFFF` / `#FAFAFA` + `1px` 细线边框）与深邃 Dark（`#000000` / `#09090B`）双主题系统，语义色（Emerald / Rose / Amber）仅用于正误反馈与考情警示。
- **临界阻尼物理动效（Spring Motion）**：引入 BUI `SmoothTabs` 滑动导航胶囊、`RollingNumber` 机械数字滚轮、`Spoiler` 粒子消散挖空背诵遮罩、`HoldButton` 长按防误触确认、`Drawer` / `Dialog` 以及全局 `prefers-reduced-motion` 无障碍适配。
- **高效率刷题工作流**：
  - 三套题库智能去重（1,826 题 → 1,636 题），保留跨库来源标记。
  - 22 节知识点挖空背诵 + 刷题错题直达本节关联考点。
  - 单选/判断答对自动连刷、各小节断点续刷、24 秒单题配速提示、`⌘K` / `Ctrl+K` 全局搜题。
  - 30 分钟全真机考模拟、最薄弱 Top 3 小节诊断、错题红榜与连续答对 2 次自动移出机制。

---

## 🚀 Linux 服务器一键部署（推荐）

支持任意主流 Linux 发行版（Ubuntu / Debian / CentOS / Rocky / Alpine / WSL2），仅需 Python 3 与 `curl`（或 `wget`），**无需在服务器上安装 Node.js 或 Nginx**。

### 1. 一键安装

**官方直连（海外服务器）：**

```bash
curl -fsSL https://raw.githubusercontent.com/HugehardJiang/mayuan-exam-prep/main/deploy/install.sh | sudo bash
```

**国内服务器加速（使用 GitHub 镜像前缀）：**

```bash
curl -fsSL https://gh-proxy.com/https://raw.githubusercontent.com/HugehardJiang/mayuan-exam-prep/main/deploy/install.sh | sudo bash -s -- --mirror https://gh-proxy.com/
```

**自定义端口 / 非 root 用户态安装：**

```bash
# 指定 3000 端口安装（自动适配 systemd 或用户态守护进程）
curl -fsSL https://raw.githubusercontent.com/HugehardJiang/mayuan-exam-prep/main/deploy/install.sh | bash -s -- --port 3000
```

安装脚本特性：
- **默认端口 `19178`（绑定 `0.0.0.0`）**：避免与常见 80/8080 端口冲突，开箱即支持外部优化线路反代直连。若启用防火墙（UFW / firewalld / 云安全组），请放行 `19178/tcp`（例如 `sudo ufw allow 19178/tcp`）。
- **自动环境识别**：root + systemd 环境安装至 `/opt/mayuan-exam-prep` 并注册开机自启服务 `mayuan-exam-prep.service`；非 root 或容器/WSL 环境自动安装至 `$HOME/.local/share/mayuan-exam-prep` 并使用 PID 守护管理。
- **原子化版本发布与安全回滚**：自动拉取 Release 校验 `SHA256SUMS.txt`，采用 `releases/<version>/` + `current` 软链切换，启动后自动探测 `/healthz`；若新版本健康检查失败则**自动回滚至上一版本**，默认保留最近 2 个版本。

### 2. 一键更新、回滚与彻底卸载

安装完成后，脚本会自动注册全局命令 `mayuan`（用户态无 root 时位于 `~/.local/bin/mayuan`）：

```bash
# 一键更新到最新版本（自动校验 SHA256，失败自动回滚）
mayuan update

# 国内服务器使用镜像更新
mayuan update --mirror https://gh-proxy.com/

# 回滚到上一个保留版本
mayuan rollback

# 修改监听端口并自动重启校验
mayuan port 3000

# 一键彻底卸载（停止服务、移除 systemd 单元、清理安装目录与软链）
mayuan uninstall -y
```

### 3. `mayuan` CLI 完整命令参考

| 命令 / 参数 | 说明 |
| :--- | :--- |
| `mayuan install` | 安装服务（默认命令） |
| `mayuan update` | 更新到最新或 `--version` 指定版本 |
| `mayuan rollback` | 回滚到上一个保留版本 |
| `mayuan status` | 查看运行模式、当前版本、健康检查与访问地址 |
| `mayuan logs [-n 100] [-f]` | 查看服务运行日志 |
| `mayuan restart` | 重启服务并验证 `/healthz` |
| `mayuan port <PORT>` | 修改监听端口并重启服务 |
| `mayuan version` | 输出当前已安装版本号 |
| `mayuan uninstall [-y]` | 彻底卸载服务与所有本地文件 |
| `--port <N>` / `MAYUAN_PORT` | 指定监听端口（默认 `19178`） |
| `--host <ADDR>` / `MAYUAN_HOST` | 指定绑定地址（默认 `0.0.0.0`） |
| `--version <vX.Y.Z\|latest>` | 指定目标版本（默认 `latest`） |
| `--dir <DIR>` / `MAYUAN_DIR` | 指定自定义安装目录 |
| `--mirror <URL>` / `GH_PROXY` | 指定 GitHub 下载加速镜像前缀 |
| `--local-tarball <PATH>` | 使用本地 `.tar.gz` 离线安装或更新 |
| `--force` | 强制覆盖当前安装 |

---

## 🌐 优化线路反向代理配置（Nginx / Caddy）

若使用国内/海外优化线路（CN2 / BGP 等）中转服务器反代源站（源站默认监听 `0.0.0.0:19178`，请先确保源站防火墙放行 `19178/tcp`），可直接复用以下配置：

> **宝塔面板用户推荐**：可直接使用仓库内置的 [`deploy/baota-proxy.conf`](deploy/baota-proxy.conf) 粘贴到宝塔反向代理配置文件，已针对性开启代理层 Gzip（`index.html` 压缩后约 400KB）、5 分钟边缘容灾短缓存、静态资源 7 天缓存与 PWA（`sw.js` / `manifest.webmanifest`）防锁死禁缓存策略。

### Nginx 反代配置示例

```nginx
server {
    listen 80;
    listen 443 ssl http2;
    server_name mayuan.example.com;

    # ssl_certificate     /path/to/fullchain.pem;
    # ssl_certificate_key /path/to/privkey.pem;

    location / {
        proxy_pass http://<源站IP>:19178;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location = /healthz {
        proxy_pass http://<源站IP>:19178/healthz;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        access_log off;
    }
}
```

### Caddy 反代配置示例（自动 HTTPS）

```caddyfile
mayuan.example.com {
    reverse_proxy http://<源站IP>:19178 {
        header_up X-Real-IP {remote_host}
        header_up X-Forwarded-For {remote_host}
        header_up X-Forwarded-Proto {scheme}
        health_uri /healthz
        health_interval 30s
    }
}
```

---

## 🐳 Docker / Docker Compose 部署

项目内置多阶段构建 `Dockerfile`（Node 22 构建 → `nginx:1.27-alpine` 静态托管与 `/healthz` 探针）：

```bash
git clone https://github.com/HugehardJiang/mayuan-exam-prep.git
cd mayuan-exam-prep

# 默认映射宿主机 19178 端口，可通过 MAYUAN_PORT 自定义
MAYUAN_PORT=19178 docker compose up -d --build

# 验证健康状态
curl -fsS http://127.0.0.1:19178/healthz
```

---

## 📥 离线包直接下载（v2.11.0）

前往 [GitHub Releases](https://github.com/HugehardJiang/mayuan-exam-prep/releases) 获取各平台免依赖离线包，所有产物均附带 `SHA256SUMS.txt`：

| 适用平台 | 发行包文件名 | 使用方式 |
| :--- | :--- | :--- |
| **Linux 服务器** | `mayuan-exam-prep-linux-server-v2.11.0.tar.gz` | 配合 `deploy/install.sh --local-tarball` 离线部署或直接运行 `deploy/serve.py` |
| **Windows** | `mayuan-exam-prep-windows-v2.11.0.zip` | 解压后双击 `启动软件_Windows.bat` |
| **macOS** | `mayuan-exam-prep-macos-v2.11.0.zip` | 解压后双击 `启动软件_Mac.command` |
| **全平台单文件** | `mayuan-exam-prep-offline-singlefile-v2.11.0.html` | 任意现代浏览器直接打开即可离线刷题 |
| **校验文件** | `SHA256SUMS.txt` | 执行 `sha256sum -c SHA256SUMS.txt` 校验完整性 |

---

## 📊 收录题库统计

| 题库 | 来源文件 | 判断题 | 单选题 | 多选题 | 合计 |
| :--- | :--- | :---: | :---: | :---: | :---: |
| `1机考·核心库` | `原始题库/1机考.docx` | 0 | 377 | 232 | 609 |
| `103·期末综合库` | `原始题库/103.docx` | 57 | 222 | 83 | 362 |
| `1000·章节强化库` | `原始题库/1000.docx`（含补录 13 题） | 0 | 854 | 1 | 855 |
| **总计（去重后 1,636 题）** | **8 章 22 节** | **57** | **1,453** | **316** | **1,826** |

---

## 🛠️ 本地开发与质量校验

```bash
# 安装依赖
npm ci

# 代码规范、格式校验、单元测试与构建
npm run lint
npm run format:check
npm test
npm run build

# 题库数据一致性与打包脚本校验
python3 -m unittest scripts/test_data_integrity.py
bash -n deploy/install.sh
python3 -m py_compile deploy/serve.py scripts/package_release.py
```

---

## 🤝 致谢与开源协议

- **上游致谢**：本项目的题库解析脚本、知识点整理与核心备考交互逻辑源自开源项目 [`YSJ862886/mayuan-exam-prep`](https://github.com/YSJ862886/mayuan-exam-prep)，特此致谢原作者的整理与贡献。
- **开源协议**：本项目基于 [MIT License](LICENSE) 开源。
