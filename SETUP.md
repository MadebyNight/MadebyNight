# 上线检查清单（SETUP）

本仓库已按**零第三方运行时 API、Dark/Light 双主题、Bento Grid 排版**完成初始化。完成以下 4 步即可正式上线：

## 1. 创建 Personal Access Token (`PROFILE_METRICS`)

`snake.yml` 仅使用内置 `GITHUB_TOKEN`，**不需要额外配置**；  
`metrics.yml` 使用 `lowlighter/metrics` 拉取统计与 3D 贡献日历，需要创建一个 PAT：

1. 打开 **GitHub Settings → Developer settings → Personal access tokens**
2. 推荐使用 **Tokens (classic)**（兼容性最稳）：
   - **Note**: `profile-metrics`
   - **Expiration**: 按需选择（建议 90 天或 1 年，或 `No expiration` 并注意权限最小化）
   - **Scopes（最小权限）**：
     - `public_repo`（若仅统计公开仓库）
     - *可选*：`repo`（若希望把私有仓库提交也计入活跃度）
     - *可选*：`read:org`（若参与了组织仓库）
   - 生成后立刻复制 Token。

> [!TIP]
> 若使用 **Fine-grained token**：仅授权本账号下需要读取的仓库，设置 Repository permissions 为 `Metadata: Read-only`、`Contents: Read-only`、`Issues: Read-only`、`Pull requests: Read-only`；注意部分 `lowlighter/metrics` 的跨仓库/组织统计仍以 Classic Token 最稳定。

## 2. 添加仓库 Secret 与 Actions 写权限

进入仓库 [`MadebyNight/MadebyNight`](https://github.com/MadebyNight/MadebyNight) 的 **Settings**：

1. **Secrets and variables → Actions → New repository secret**
   - **Name**: `PROFILE_METRICS`
   - **Secret**: 粘贴第 1 步生成的 Token
2. **Actions → General → Workflow permissions**
   - 勾选 **Read and write permissions**
   - 点击 **Save**（确保 Actions 能将生成的 SVG 提交回 `main` 分支）

## 3. 推送代码并首次手动触发 Workflows

```bash
git add .
git commit -m "feat: initialize bento profile with baked dark/light SVGs"
git push origin main
```

推送后，进入仓库 **Actions** 标签页，依次手动运行一次：

1. **Bake Contribution Snake** → `Run workflow`（生成 `assets/snake-light.svg` 与 `assets/snake-dark.svg`）
2. **Bake Profile Metrics** → `Run workflow`（依次生成 `dark` / `light` 共 6 张 `assets/metrics-*.svg`）

等待运行完成后刷新你的 GitHub 主页，所有模块即会完整显示。之后将由定时任务自动更新：

| Workflow | 调度时间（北京时间） | 生成文件 |
| --- | --- | --- |
| `metrics.yml` | 每天 `02:00` | `assets/metrics-{overview,habits,isocalendar}-{dark,light}.svg` |
| `snake.yml` | 每天 `03:00` | `assets/snake-{dark,light}.svg` |

## 4. 个性化微调（可选）

- **替换邮箱 / 社交链接**：编辑 `README.md` 中的 Contact 单元格（默认已填入 GitHub 主页与 noreply 邮箱）。
- **更换精选项目**：编辑 `README.md` 中 `Selected Projects` 四个 Bento 卡片。
- **更换头图文案或配色**：直接编辑 `assets/banner-dark.svg` 与 `assets/banner-light.svg`（均为纯原生 SVG，无外部字体依赖）。
- **调整统计时区 / 配色**：编辑 `.github/workflows/metrics.yml` 中的 `config_timezone` 和 `matrix.include` 色板。

## 常见问题排查

- **首页部分图片暂时裂图**：首次推送后需先手动触发一次 `metrics.yml` 和 `snake.yml`，待 `assets/` 下生成对应 SVG 后即恢复正常。
- **`metrics.yml` 报错 `403 Resource not accessible by integration`**：检查第 2 步是否已开启 `Read and write permissions`。
- **`metrics.yml` 报错 `Bad credentials` / 限流**：检查 `PROFILE_METRICS` 是否填写正确或已过期。
- **切换主题后颜色没变**：GitHub 右上角 **Settings → Appearance → Theme mode** 切换后刷新页面；本方案使用 `<picture>` + `prefers-color-scheme`，直接响应 GitHub 主题设置。
