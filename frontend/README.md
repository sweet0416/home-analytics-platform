# Home Analytics Platform Frontend

Phase 7 initializes the Vue 3 frontend foundation:

- Vite + TypeScript
- Vue Router
- Pinia
- Axios API client
- Element Plus
- ECharts-ready chart theme
- Dark admin layout
- Lottery plugin pages

Run locally after installing dependencies:

```powershell
cd frontend
pnpm install
pnpm dev
```

Run with Docker:

```powershell
docker build -t hap-frontend .
docker run --rm -p 8080:80 hap-frontend
```

### 检查离开页面后的回填轮询

在 `frontend` 目录启动本地 HAP，再从第二个终端运行 Meta MemLab 的页面往返测试。

```powershell
pnpm build
pnpm exec vite preview --host 127.0.0.1 --port 4387 --strictPort
```

```powershell
npx --yes memlab@2.0.7 run --scenario tests/memlab/backfill-navigation.cjs --skip-warmup
$env:HAP_MEMLAB_PAGE = "data-health"
npx --yes memlab@2.0.7 run --scenario tests/memlab/backfill-navigation.cjs --skip-warmup
Remove-Item Env:HAP_MEMLAB_PAGE
```

两次分别覆盖大乐透概览和数据健康页。测试在浏览器内拦截 API，用模拟的回填响应重现「点击回填后立即离开」；完成一次状态读取后，旧页面继续轮询会触发断言。MemLab 同时采集进入、操作、返回三个阶段的堆快照。已有 Chromium 的环境可传 `--chromium-binary <浏览器路径>`。详见 [Meta MemLab](https://github.com/meta/memlab)。
